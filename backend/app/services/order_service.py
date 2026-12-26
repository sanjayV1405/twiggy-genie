"""Order preview and order lifecycle foundation services.

Note: The secure single-use confirmation-ID issuance/consumption flow belongs
to the dedicated secure order-confirmation phase. ``create_order_from_confirmation``
requires an existing ``Confirmation`` record and enforces all integrity checks.
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.models.cart import Cart, CartItem
from app.models.catalog import Dish, Restaurant
from app.models.order import Confirmation, Order, OrderEvent, OrderItem
from app.models.user import User, UserProfile
from app.schemas.commerce import (
    CartItemDetail,
    EtaResponse,
    OrderEventRecord,
    OrderItemSnapshot,
    OrderListResponse,
    OrderPreviewRequest,
    OrderPreviewResponse,
    OrderResponse,
    RestaurantSummary,
)
from app.services.eta_service import estimate_delivery_eta
from app.services.safety_engine import evaluate_cart_safety

# Strict state transition table
ALLOWED_ORDER_TRANSITIONS: dict[str, set[str]] = {
    "placed": {"accepted", "cancelled"},
    "accepted": {"preparing", "cancelled"},
    "preparing": {"out_for_delivery"},
    "out_for_delivery": {"delivered"},
    "delivered": set(),
    "cancelled": set(),
}

CANCELLABLE_STATUSES: set[str] = {"placed", "accepted"}


def preview_order(
    db: Session,
    user: User,
    payload: OrderPreviewRequest,
) -> OrderPreviewResponse:
    """Deterministically validate the active cart without creating any order."""
    cart = db.scalar(
        select(Cart).where(Cart.user_id == user.id, Cart.status == "active")
    )
    if cart is None:
        return OrderPreviewResponse(
            is_orderable=False,
            rejection_reasons=["Cart is empty."],
        )

    rest = db.get(Restaurant, cart.restaurant_id)
    rows = db.execute(
        select(CartItem, Dish)
        .join(Dish, Dish.id == CartItem.dish_id)
        .where(CartItem.cart_id == cart.id)
        .order_by(CartItem.dish_id.asc())
    ).all()

    if not rows:
        return OrderPreviewResponse(
            cart_id=cart.id,
            is_orderable=False,
            rejection_reasons=["Cart is empty."],
        )

    profile = db.get(UserProfile, user.id)
    decision = evaluate_cart_safety(
        rest,
        [(dish, ci.quantity) for ci, dish in rows],
        diet=profile.diet if profile else None,
        user_allergens=profile.allergens if profile else None,
        budget_inr=profile.budget_inr if profile else None,
    )

    warnings: list[str] = list(decision.warnings)
    rejection_reasons: list[str] = list(decision.metadata.get("rejection_reasons", []))

    items: list[CartItemDetail] = []
    subtotal = 0
    max_prep = 1

    for ci, dish in rows:
        unit_price = dish.price
        line_total = unit_price * ci.quantity
        subtotal += line_total
        max_prep = max(max_prep, dish.prep_minutes)

        if ci.unit_price_snapshot != dish.price:
            warnings.append(
                f"Price for '{dish.name}' ({dish.id}) updated from "
                f"INR {ci.unit_price_snapshot} to INR {dish.price}."
            )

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

    # Resolve coordinates: request coords take precedence, then profile coords, else city-centre fallback
    lat = payload.customer_lat
    lng = payload.customer_lng
    if (lat is None or lng is None) and profile is not None:
        if profile.address_lat is not None and profile.address_lng is not None:
            lat = profile.address_lat
            lng = profile.address_lng

    eta_resp: EtaResponse | None = None
    rest_summary: RestaurantSummary | None = None
    if rest is not None:
        eta = estimate_delivery_eta(
            restaurant_lat=rest.lat,
            restaurant_lng=rest.lng,
            city=rest.city,
            prep_minutes=max_prep,
            customer_lat=lat,
            customer_lng=lng,
        )
        eta_resp = EtaResponse(
            prep_minutes=eta.prep_minutes,
            travel_minutes=eta.travel_minutes,
            buffer_minutes=eta.buffer_minutes,
            total_eta_minutes=eta.total_eta_minutes,
            distance_km=eta.distance_km,
            eta_is_estimated=eta.eta_is_estimated,
            coordinate_source=eta.coordinate_source,
        )
        rest_summary = RestaurantSummary(
            id=rest.id,
            name=rest.name,
            city=rest.city,
            cuisine=rest.cuisine,
            description=rest.description,
            lat=rest.lat,
            lng=rest.lng,
            rating=float(rest.rating),
            open_hours=rest.open_hours,
            is_open=rest.is_open,
            price_band=rest.price_band,
            estimated_eta_minutes=eta.total_eta_minutes,
            eta_is_estimated=eta.eta_is_estimated,
        )

    return OrderPreviewResponse(
        cart_id=cart.id,
        restaurant=rest_summary,
        items=items,
        subtotal_inr=subtotal,
        total_inr=subtotal,
        eta=eta_resp,
        is_orderable=len(rejection_reasons) == 0,
        warnings=warnings,
        rejection_reasons=rejection_reasons,
    )


def _serialize_order(db: Session, order: Order) -> OrderResponse:
    item_rows = db.scalars(
        select(OrderItem)
        .where(OrderItem.order_id == order.id)
        .order_by(OrderItem.dish_id.asc())
    ).all()
    event_rows = db.scalars(
        select(OrderEvent)
        .where(OrderEvent.order_id == order.id)
        .order_by(OrderEvent.created_at.asc(), OrderEvent.id.asc())
    ).all()

    return OrderResponse(
        id=order.id,
        restaurant_id=order.restaurant_id,
        status=order.status,  # type: ignore[arg-type]
        subtotal_inr=order.subtotal_inr,
        total_inr=order.total_inr,
        delivery_address=order.delivery_address,
        estimated_eta_minutes=order.estimated_eta_minutes,
        eta_is_estimated=order.eta_is_estimated,
        placed_at=order.placed_at,
        updated_at=order.updated_at,
        items=[
            OrderItemSnapshot(
                dish_id=it.dish_id,
                dish_name_snapshot=it.dish_name_snapshot,
                quantity=it.quantity,
                unit_price_inr=it.unit_price_inr,
                line_total_inr=it.line_total_inr,
            )
            for it in item_rows
        ],
        events=[
            OrderEventRecord(
                event_type=ev.event_type,
                payload=dict(ev.payload or {}),
                created_at=ev.created_at,
            )
            for ev in event_rows
        ],
    )


def create_order_from_confirmation(
    db: Session,
    *,
    user: User,
    cart: Cart,
    confirmation: Confirmation,
    idempotency_key: str,
    delivery_address: str,
    customer_lat: float | None = None,
    customer_lng: float | None = None,
) -> OrderResponse:
    """Lifecycle foundation creating an immutable order snapshot in status 'placed'.

    Enforces ownership, open restaurant status, and server-side price recalculation.
    """
    if cart.user_id != user.id or confirmation.user_id != user.id:
        raise AppException(
            message="Order ownership validation failed.",
            status_code=status.HTTP_403_FORBIDDEN,
            error_code="forbidden",
        )

    rest = db.get(Restaurant, cart.restaurant_id)
    if rest is None or not rest.is_open:
        raise AppException(
            message="Closed restaurants cannot accept new orders.",
            status_code=status.HTTP_409_CONFLICT,
            error_code="restaurant_closed",
        )

    rows = db.execute(
        select(CartItem, Dish)
        .join(Dish, Dish.id == CartItem.dish_id)
        .where(CartItem.cart_id == cart.id)
        .order_by(CartItem.dish_id.asc())
    ).all()
    if not rows:
        raise AppException(
            message="Cannot create an order from an empty cart.",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="empty_cart",
        )

    subtotal = 0
    max_prep = 1
    snapshot_items: list[OrderItem] = []
    for ci, dish in rows:
        line_total = dish.price * ci.quantity
        subtotal += line_total
        max_prep = max(max_prep, dish.prep_minutes)
        snapshot_items.append(
            OrderItem(
                dish_id=dish.id,
                dish_name_snapshot=dish.name,
                quantity=ci.quantity,
                unit_price_inr=dish.price,
                line_total_inr=line_total,
            )
        )

    eta = estimate_delivery_eta(
        restaurant_lat=rest.lat,
        restaurant_lng=rest.lng,
        city=rest.city,
        prep_minutes=max_prep,
        customer_lat=customer_lat,
        customer_lng=customer_lng,
    )

    order = Order(
        user_id=user.id,
        restaurant_id=rest.id,
        confirmation_id=confirmation.id,
        idempotency_key=idempotency_key,
        status="placed",
        subtotal_inr=subtotal,
        total_inr=subtotal,
        delivery_address=delivery_address.strip(),
        estimated_eta_minutes=eta.total_eta_minutes,
        eta_is_estimated=eta.eta_is_estimated,
    )
    db.add(order)
    db.flush()

    for oi in snapshot_items:
        oi.order_id = order.id
        db.add(oi)

    db.add(
        OrderEvent(
            order_id=order.id,
            user_id=user.id,
            event_type="order_placed",
            payload={
                "status": "placed",
                "total_inr": subtotal,
                "restaurant_id": rest.id,
                "eta_minutes": eta.total_eta_minutes,
                "eta_is_estimated": eta.eta_is_estimated,
            },
        )
    )
    cart.status = "checked_out"
    db.commit()
    db.refresh(order)
    return _serialize_order(db, order)


def _get_owned_order(db: Session, user: User, order_id: uuid.UUID) -> Order:
    order = db.scalar(
        select(Order).where(Order.id == order_id, Order.user_id == user.id)
    )
    if order is None:
        raise AppException(
            message="Order not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="order_not_found",
        )
    return order


def list_user_orders(db: Session, user: User) -> OrderListResponse:
    orders = db.scalars(
        select(Order)
        .where(Order.user_id == user.id)
        .order_by(Order.placed_at.desc())
    ).all()
    return OrderListResponse(
        items=[_serialize_order(db, o) for o in orders],
        total=len(orders),
    )


def get_user_order(db: Session, user: User, order_id: uuid.UUID) -> OrderResponse:
    order = _get_owned_order(db, user, order_id)
    return _serialize_order(db, order)


def transition_order_status(
    db: Session,
    user: User,
    order_id: uuid.UUID,
    *,
    new_status: str,
    note: str | None = None,
) -> OrderResponse:
    order = _get_owned_order(db, user, order_id)
    allowed = ALLOWED_ORDER_TRANSITIONS.get(order.status, set())
    if new_status not in allowed:
        raise AppException(
            message=(
                f"Invalid transition from '{order.status}' to '{new_status}'."
            ),
            status_code=status.HTTP_409_CONFLICT,
            error_code="invalid_order_transition",
        )

    previous_status = order.status
    order.status = new_status
    payload: dict[str, Any] = {
        "from_status": previous_status,
        "to_status": new_status,
    }
    if note:
        payload["note"] = note.strip()

    db.add(
        OrderEvent(
            order_id=order.id,
            user_id=user.id,
            event_type=f"order_{new_status}",
            payload=payload,
        )
    )
    db.commit()
    db.refresh(order)
    return _serialize_order(db, order)


def cancel_order(
    db: Session,
    user: User,
    order_id: uuid.UUID,
    *,
    reason: str | None = None,
) -> OrderResponse:
    order = _get_owned_order(db, user, order_id)
    if order.status not in CANCELLABLE_STATUSES:
        raise AppException(
            message=f"Order in status '{order.status}' cannot be cancelled.",
            status_code=status.HTTP_409_CONFLICT,
            error_code="order_not_cancellable",
        )
    return transition_order_status(
        db, user, order_id, new_status="cancelled", note=reason
    )
