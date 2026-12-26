"""Authenticated single-active-cart service with deterministic safety enforcement."""

from __future__ import annotations

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.models.cart import Cart, CartItem
from app.models.catalog import Dish, Restaurant
from app.models.user import User, UserProfile
from app.schemas.commerce import CartItemDetail, CartResponse
from app.services.safety_engine import (
    REASON_RESTAURANT_CLOSED,
    evaluate_cart_safety,
    evaluate_dish_safety,
)


def _invalidate_open_confirmations(db: Session, cart_id) -> None:
    """Invalidate unconsumed confirmations whenever cart contents change."""
    from app.services.confirmation_service import invalidate_open_confirmations_for_cart

    invalidate_open_confirmations_for_cart(db, cart_id)


def _get_active_cart(
    db: Session,
    user: User,
    *,
    for_update: bool = False,
) -> Cart | None:
    stmt = select(Cart).where(Cart.user_id == user.id, Cart.status == "active")
    if for_update and db.bind is not None and db.bind.dialect.name == "postgresql":
        stmt = stmt.with_for_update()
    return db.scalar(stmt)


def _compute_cart_total(db: Session, cart: Cart) -> int:
    rows = db.execute(
        select(CartItem.quantity, Dish.price)
        .join(Dish, Dish.id == CartItem.dish_id)
        .where(CartItem.cart_id == cart.id)
    ).all()
    return sum(qty * price for qty, price in rows)


def _serialize_cart(db: Session, cart: Cart | None) -> CartResponse:
    if cart is None:
        return CartResponse()

    rest = db.get(Restaurant, cart.restaurant_id)
    rows = db.execute(
        select(CartItem, Dish)
        .join(Dish, Dish.id == CartItem.dish_id)
        .where(CartItem.cart_id == cart.id)
        .order_by(CartItem.dish_id.asc())
    ).all()

    items: list[CartItemDetail] = []
    subtotal = 0
    item_count = 0
    for ci, dish in rows:
        # Always recalculate authoritative price from current DB dish row
        unit_price = dish.price
        line_total = unit_price * ci.quantity
        subtotal += line_total
        item_count += ci.quantity
        items.append(
            CartItemDetail(
                dish_id=dish.id,
                name=dish.name,
                quantity=ci.quantity,
                unit_price_inr=unit_price,
                line_total_inr=line_total,
                veg_type=dish.veg_type,
                jain_friendly=dish.jain_friendly,
                spice_level=dish.spice_level,
                allergens=list(dish.allergens or []),
                prep_minutes=dish.prep_minutes,
            )
        )

    return CartResponse(
        cart_id=cart.id,
        restaurant_id=cart.restaurant_id,
        restaurant_name=rest.name if rest else None,
        restaurant_is_open=rest.is_open if rest else None,
        version=cart.version,
        items=items,
        item_count=item_count,
        subtotal_inr=subtotal,
    )


def get_user_cart(db: Session, user: User) -> CartResponse:
    cart = _get_active_cart(db, user)
    return _serialize_cart(db, cart)


def add_item_to_cart(
    db: Session,
    user: User,
    *,
    dish_id: str,
    quantity: int,
) -> CartResponse:
    dish = db.get(Dish, dish_id)
    if dish is None:
        raise AppException(
            message=f"Dish '{dish_id}' not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="dish_not_found",
        )

    rest = db.get(Restaurant, dish.restaurant_id)
    if rest is None or not rest.is_open:
        raise AppException(
            message="Cannot add items from a closed or unavailable restaurant.",
            status_code=status.HTTP_409_CONFLICT,
            error_code=REASON_RESTAURANT_CLOSED,
            details={"reason_code": REASON_RESTAURANT_CLOSED},
        )

    cart = _get_active_cart(db, user, for_update=True)
    if cart is not None and cart.restaurant_id != dish.restaurant_id:
        raise AppException(
            message=(
                f"Active cart already contains items from restaurant '{cart.restaurant_id}'. "
                "Remove existing items before adding dishes from another restaurant."
            ),
            status_code=status.HTTP_409_CONFLICT,
            error_code="mixed_restaurant_cart",
        )

    existing_item = (
        db.scalar(
            select(CartItem).where(
                CartItem.cart_id == cart.id,
                CartItem.dish_id == dish.id,
            )
        )
        if cart is not None
        else None
    )
    if existing_item is not None and existing_item.quantity + quantity > 50:
        raise AppException(
            message="Total quantity for a single dish cannot exceed 50.",
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            error_code="quantity_limit_exceeded",
        )

    # Deterministic safety engine check (diet, allergens, authoritative budget)
    profile = db.get(UserProfile, user.id)
    current_total = _compute_cart_total(db, cart) if cart is not None else 0
    proposed_total = current_total + (dish.price * quantity)
    decision = evaluate_dish_safety(
        dish,
        rest,
        diet=profile.diet if profile else None,
        user_allergens=profile.allergens if profile else None,
        proposed_total_inr=proposed_total,
        budget_inr=profile.budget_inr if profile else None,
    )
    if not decision.allowed:
        raise AppException(
            message=decision.message,
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            error_code=decision.reason_code,
            details=decision.to_dict(),
        )

    if cart is None:
        cart = Cart(
            user_id=user.id,
            restaurant_id=dish.restaurant_id,
            status="active",
            version=1,
        )
        db.add(cart)
        db.flush()

    if existing_item is not None:
        existing_item.quantity += quantity
        existing_item.unit_price_snapshot = dish.price
    else:
        db.add(
            CartItem(
                cart_id=cart.id,
                dish_id=dish.id,
                quantity=quantity,
                unit_price_snapshot=dish.price,
            )
        )

    cart.version += 1
    _invalidate_open_confirmations(db, cart.id)
    db.commit()
    db.refresh(cart)
    return _serialize_cart(db, cart)


def update_cart_item_quantity(
    db: Session,
    user: User,
    *,
    dish_id: str,
    quantity: int,
) -> CartResponse:
    cart = _get_active_cart(db, user, for_update=True)
    if cart is None:
        raise AppException(
            message="No active cart found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="cart_not_found",
        )

    item = db.scalar(
        select(CartItem).where(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish_id,
        )
    )
    if item is None:
        raise AppException(
            message=f"Dish '{dish_id}' is not in the active cart.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="cart_item_not_found",
        )

    dish = db.get(Dish, dish_id)
    if dish is None:
        raise AppException(
            message=f"Dish '{dish_id}' is no longer available.",
            status_code=status.HTTP_409_CONFLICT,
            error_code="dish_unavailable",
        )

    rest = db.get(Restaurant, cart.restaurant_id)
    profile = db.get(UserProfile, user.id)

    # Revalidate full cart with the proposed updated quantity
    rows = db.execute(
        select(CartItem, Dish)
        .join(Dish, Dish.id == CartItem.dish_id)
        .where(CartItem.cart_id == cart.id)
    ).all()
    proposed_items: list[tuple[Dish, int]] = [
        (d, quantity if ci.dish_id == dish_id else ci.quantity) for ci, d in rows
    ]
    decision = evaluate_cart_safety(
        rest,
        proposed_items,
        diet=profile.diet if profile else None,
        user_allergens=profile.allergens if profile else None,
        budget_inr=profile.budget_inr if profile else None,
    )
    if not decision.allowed:
        code = (
            status.HTTP_409_CONFLICT
            if decision.reason_code == REASON_RESTAURANT_CLOSED
            else status.HTTP_422_UNPROCESSABLE_CONTENT
        )
        raise AppException(
            message=decision.message,
            status_code=code,
            error_code=decision.reason_code,
            details=decision.to_dict(),
        )

    item.quantity = quantity
    item.unit_price_snapshot = dish.price
    cart.version += 1
    _invalidate_open_confirmations(db, cart.id)
    db.commit()
    db.refresh(cart)
    return _serialize_cart(db, cart)


def remove_cart_item(
    db: Session,
    user: User,
    *,
    dish_id: str,
) -> CartResponse:
    cart = _get_active_cart(db, user, for_update=True)
    if cart is None:
        raise AppException(
            message="No active cart found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="cart_not_found",
        )

    item = db.scalar(
        select(CartItem).where(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish_id,
        )
    )
    if item is None:
        raise AppException(
            message=f"Dish '{dish_id}' is not in the active cart.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="cart_item_not_found",
        )

    db.delete(item)
    cart.version += 1
    _invalidate_open_confirmations(db, cart.id)
    db.flush()

    remaining = db.scalar(
        select(CartItem.id).where(CartItem.cart_id == cart.id).limit(1)
    )
    if remaining is None:
        cart.status = "abandoned"
        db.commit()
        return CartResponse()

    db.commit()
    db.refresh(cart)
    return _serialize_cart(db, cart)
