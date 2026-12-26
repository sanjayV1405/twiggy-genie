"""Secure order confirmation lifecycle service (Phase 06).

Enforces:
1. Canonical SHA-256 snapshot binding (user, cart, version, items, DB prices, address, profile, safety).
2. Configurable expiration.
3. Single-use atomic consumption via conditional UPDATE (prevents replay & races).
4. Two distinct explicit confirmation steps for orders strictly above INR 2,000
   (exactly INR 2,000 requires only ONE confirmation).
5. Full Phase 5 safety engine revalidation at both issuance and order placement.
6. Cryptographic secret hashing (SHA-256) — raw secret returned only on issuance, never logged.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import status
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.core.security import generate_opaque_token, hash_access_token
from app.models.cart import Cart, CartItem
from app.models.catalog import Dish, Restaurant
from app.models.order import Confirmation, Order, OrderEvent, OrderItem
from app.models.user import User, UserProfile
from app.schemas.commerce import OrderResponse
from app.schemas.confirmation import (
    ConfirmationIssueResponse,
    ConfirmationStatusResponse,
)
from app.services.eta_service import estimate_delivery_eta
from app.services.order_service import _serialize_order
from app.services.safety_engine import (
    canonical_allergens,
    evaluate_cart_safety,
)

HIGH_VALUE_THRESHOLD_INR = 2000
DEFAULT_CONFIRMATION_TTL_SECONDS = 300  # 5 minutes


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _load_active_cart_state(
    db: Session,
    user: User,
    cart_id: uuid.UUID | None = None,
) -> tuple[Cart, Restaurant, list[tuple[Dish, int]], UserProfile | None]:
    stmt = select(Cart).where(Cart.user_id == user.id, Cart.status == "active")
    if cart_id is not None:
        stmt = stmt.where(Cart.id == cart_id)
    cart = db.scalar(stmt)
    if cart is None:
        raise AppException(
            message="No active cart found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="cart_not_found",
        )

    rest = db.get(Restaurant, cart.restaurant_id)
    rows = db.execute(
        select(CartItem, Dish)
        .join(Dish, Dish.id == CartItem.dish_id)
        .where(CartItem.cart_id == cart.id)
        .order_by(CartItem.dish_id.asc())
    ).all()
    if not rows:
        raise AppException(
            message="Cart is empty.",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="empty_cart",
        )

    profile = db.get(UserProfile, user.id)
    items = [(dish, ci.quantity) for ci, dish in rows]
    assert rest is not None
    return cart, rest, items, profile


def compute_cart_snapshot_hash(
    *,
    user_id: uuid.UUID,
    cart: Cart,
    restaurant: Restaurant,
    items: list[tuple[Dish, int]],
    delivery_address: str,
    profile: UserProfile | None,
    safety_allowed: bool,
) -> tuple[str, int]:
    """Compute canonical SHA-256 snapshot hash and exact integer INR subtotal."""
    sorted_items = sorted(items, key=lambda pair: pair[0].id)
    item_payload = []
    subtotal = 0
    for dish, qty in sorted_items:
        unit_price = int(dish.price)
        line_total = unit_price * int(qty)
        subtotal += line_total
        item_payload.append(
            {
                "dish_id": dish.id,
                "quantity": int(qty),
                "unit_price_inr": unit_price,
                "line_total_inr": line_total,
            }
        )

    snapshot = {
        "currency": "INR",
        "user_id": str(user_id),
        "cart_id": str(cart.id),
        "cart_version": int(cart.version),
        "restaurant_id": restaurant.id,
        "delivery_address": delivery_address.strip(),
        "items": item_payload,
        "subtotal_inr": subtotal,
        "total_inr": subtotal,
        "profile_constraints": {
            "diet": profile.diet if profile else None,
            "allergens": sorted(canonical_allergens(profile.allergens if profile else [])),
            "budget_inr": profile.budget_inr if profile else None,
        },
        "safety_allowed": bool(safety_allowed),
    }
    canonical = json.dumps(snapshot, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest(), subtotal


def invalidate_open_confirmations_for_cart(db: Session, cart_id: uuid.UUID) -> None:
    """Invalidate any unconsumed confirmations whenever a cart is mutated."""
    now = datetime.now(timezone.utc)
    db.execute(
        update(Confirmation)
        .where(
            Confirmation.cart_id == cart_id,
            Confirmation.consumed_at.is_(None),
            Confirmation.invalidated_at.is_(None),
            Confirmation.status.in_(["issued", "first_confirmed", "ready_to_place"]),
        )
        .values(status="invalidated", invalidated_at=now)
    )


def _to_status_response(conf: Confirmation) -> ConfirmationStatusResponse:
    return ConfirmationStatusResponse(
        confirmation_id=conf.id,
        cart_id=conf.cart_id,
        status=conf.status,  # type: ignore[arg-type]
        currency="INR",
        subtotal_inr=conf.subtotal_inr,
        total_inr=conf.total_inr,
        requires_double_confirm=conf.requires_double_confirm,
        required_confirmations=2 if conf.requires_double_confirm else 1,
        confirmation_count=conf.confirmation_count,
        first_confirmed_at=conf.first_confirmed_at,
        second_confirmed_at=conf.second_confirmed_at,
        expires_at=conf.expires_at,
        consumed_at=conf.consumed_at,
        invalidated_at=conf.invalidated_at,
        order_id=conf.order_id,
    )


def _verify_owned_confirmation(
    db: Session,
    user: User,
    confirmation_id: uuid.UUID,
    raw_secret: str | None = None,
) -> Confirmation:
    conf = db.scalar(
        select(Confirmation).where(
            Confirmation.id == confirmation_id,
            Confirmation.user_id == user.id,
        )
    )
    if conf is None:
        raise AppException(
            message="Confirmation not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="confirmation_not_found",
        )
    if raw_secret is not None:
        if not conf.secret_hash or not hmac.compare_digest(
            hash_access_token(raw_secret), conf.secret_hash
        ):
            raise AppException(
                message="Invalid confirmation secret.",
                status_code=status.HTTP_403_FORBIDDEN,
                error_code="invalid_confirmation_secret",
            )
    return conf


def _assert_not_expired_or_terminal(db: Session, conf: Confirmation) -> None:
    now = datetime.now(timezone.utc)
    if conf.consumed_at is not None or conf.status == "consumed":
        raise AppException(
            message="Confirmation has already been used.",
            status_code=status.HTTP_409_CONFLICT,
            error_code="confirmation_already_consumed",
        )
    if conf.invalidated_at is not None or conf.status == "invalidated":
        raise AppException(
            message="Confirmation was invalidated because the cart or preferences changed.",
            status_code=status.HTTP_409_CONFLICT,
            error_code="confirmation_invalidated",
        )
    if _as_utc(conf.expires_at) <= now or conf.status == "expired":
        conf.status = "expired"
        db.commit()
        raise AppException(
            message="Confirmation has expired. Please request a new preview and confirmation.",
            status_code=status.HTTP_409_CONFLICT,
            error_code="confirmation_expired",
        )


def _revalidate_snapshot(
    db: Session,
    user: User,
    conf: Confirmation,
) -> tuple[Cart, Restaurant, list[tuple[Dish, int]], int]:
    """Recompute snapshot & re-run Phase 5 safety engine. Invalidates confirmation on drift."""
    cart, rest, items, profile = _load_active_cart_state(db, user, cart_id=conf.cart_id)
    decision = evaluate_cart_safety(
        rest,
        items,
        diet=profile.diet if profile else None,
        user_allergens=profile.allergens if profile else None,
        budget_inr=profile.budget_inr if profile else None,
    )
    if not decision.allowed:
        conf.status = "invalidated"
        conf.invalidated_at = datetime.now(timezone.utc)
        db.add(
            OrderEvent(
                user_id=user.id,
                event_type="confirmation_safety_rejected",
                payload={"confirmation_id": str(conf.id), "reason_code": decision.reason_code},
            )
        )
        db.commit()
        raise AppException(
            message=decision.message,
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            error_code=decision.reason_code,
            details=decision.to_dict(),
        )

    current_hash, current_total = compute_cart_snapshot_hash(
        user_id=user.id,
        cart=cart,
        restaurant=rest,
        items=items,
        delivery_address=conf.delivery_address,
        profile=profile,
        safety_allowed=decision.allowed,
    )
    if current_hash != conf.cart_snapshot_hash or cart.version != conf.cart_version:
        conf.status = "invalidated"
        conf.invalidated_at = datetime.now(timezone.utc)
        db.add(
            OrderEvent(
                user_id=user.id,
                event_type="confirmation_snapshot_mismatch",
                payload={"confirmation_id": str(conf.id)},
            )
        )
        db.commit()
        raise AppException(
            message=(
                "Cart contents, prices, or preferences changed since confirmation "
                "was issued. Please request a fresh confirmation."
            ),
            status_code=status.HTTP_409_CONFLICT,
            error_code="confirmation_snapshot_mismatch",
        )

    return cart, rest, items, current_total


def issue_confirmation(
    db: Session,
    user: User,
    *,
    delivery_address: str,
    ttl_seconds: int = DEFAULT_CONFIRMATION_TTL_SECONDS,
) -> ConfirmationIssueResponse:
    """Issue a snapshot-bound confirmation from the user's validated active cart."""
    clean_address = delivery_address.strip()
    cart, rest, items, profile = _load_active_cart_state(db, user)

    decision = evaluate_cart_safety(
        rest,
        items,
        diet=profile.diet if profile else None,
        user_allergens=profile.allergens if profile else None,
        budget_inr=profile.budget_inr if profile else None,
    )
    if not decision.allowed:
        raise AppException(
            message=decision.message,
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            error_code=decision.reason_code,
            details=decision.to_dict(),
        )

    # Invalidate any older open confirmations for this cart
    invalidate_open_confirmations_for_cart(db, cart.id)

    snapshot_hash, total_inr = compute_cart_snapshot_hash(
        user_id=user.id,
        cart=cart,
        restaurant=rest,
        items=items,
        delivery_address=clean_address,
        profile=profile,
        safety_allowed=decision.allowed,
    )
    # Strictly ABOVE INR 2,000 requires two distinct confirmations
    requires_double = total_inr > HIGH_VALUE_THRESHOLD_INR
    raw_secret = generate_opaque_token(32)
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=ttl_seconds)

    conf = Confirmation(
        user_id=user.id,
        cart_id=cart.id,
        cart_version=cart.version,
        cart_snapshot_hash=snapshot_hash,
        secret_hash=hash_access_token(raw_secret),
        subtotal_inr=total_inr,
        total_inr=total_inr,
        currency="INR",
        delivery_address=clean_address,
        status="issued",
        confirmation_count=0,
        requires_double_confirm=requires_double,
        expires_at=expires_at,
    )
    db.add(conf)
    db.add(
        OrderEvent(
            user_id=user.id,
            event_type="confirmation_issued",
            payload={
                "total_inr": total_inr,
                "requires_double_confirm": requires_double,
            },
        )
    )
    db.commit()
    db.refresh(conf)

    required = 2 if requires_double else 1
    msg = (
        f"High-value order of INR {total_inr} requires two separate explicit confirmations."
        if requires_double
        else f"Order of INR {total_inr} requires one explicit confirmation."
    )
    return ConfirmationIssueResponse(
        confirmation_id=conf.id,
        confirmation_secret=raw_secret,
        status="issued",
        currency="INR",
        subtotal_inr=conf.subtotal_inr,
        total_inr=conf.total_inr,
        requires_double_confirm=requires_double,
        required_confirmations=required,
        confirmation_count=0,
        expires_at=conf.expires_at,
        message=msg,
    )


def submit_first_confirmation(
    db: Session,
    user: User,
    confirmation_id: uuid.UUID,
    raw_secret: str,
) -> ConfirmationStatusResponse:
    """Record the first explicit confirmation step."""
    conf = _verify_owned_confirmation(db, user, confirmation_id, raw_secret)
    _assert_not_expired_or_terminal(db, conf)
    if conf.status != "issued" or conf.confirmation_count != 0:
        raise AppException(
            message="First confirmation step has already been recorded or is not allowed in current state.",
            status_code=status.HTTP_409_CONFLICT,
            error_code="invalid_confirmation_state",
        )

    _revalidate_snapshot(db, user, conf)

    now = datetime.now(timezone.utc)
    conf.first_confirmed_at = now
    conf.confirmation_count = 1
    conf.status = "first_confirmed" if conf.requires_double_confirm else "ready_to_place"
    db.add(
        OrderEvent(
            user_id=user.id,
            event_type="confirmation_first_step",
            payload={"confirmation_id": str(conf.id), "total_inr": conf.total_inr},
        )
    )
    db.commit()
    db.refresh(conf)
    return _to_status_response(conf)


def submit_second_confirmation(
    db: Session,
    user: User,
    confirmation_id: uuid.UUID,
    raw_secret: str,
) -> ConfirmationStatusResponse:
    """Record the distinct second explicit confirmation step for orders > INR 2,000."""
    conf = _verify_owned_confirmation(db, user, confirmation_id, raw_secret)
    _assert_not_expired_or_terminal(db, conf)
    if not conf.requires_double_confirm:
        raise AppException(
            message="Second confirmation is not required for orders at or below INR 2,000.",
            status_code=status.HTTP_409_CONFLICT,
            error_code="second_confirmation_not_required",
        )
    if conf.status != "first_confirmed" or conf.confirmation_count != 1:
        raise AppException(
            message="First explicit confirmation must be completed before the second step.",
            status_code=status.HTTP_409_CONFLICT,
            error_code="invalid_confirmation_state",
        )

    _revalidate_snapshot(db, user, conf)

    now = datetime.now(timezone.utc)
    conf.second_confirmed_at = now
    conf.confirmation_count = 2
    conf.status = "ready_to_place"
    db.add(
        OrderEvent(
            user_id=user.id,
            event_type="confirmation_second_step",
            payload={"confirmation_id": str(conf.id), "total_inr": conf.total_inr},
        )
    )
    db.commit()
    db.refresh(conf)
    return _to_status_response(conf)


def get_confirmation_status(
    db: Session,
    user: User,
    confirmation_id: uuid.UUID,
) -> ConfirmationStatusResponse:
    conf = _verify_owned_confirmation(db, user, confirmation_id)
    now = datetime.now(timezone.utc)
    if (
        conf.consumed_at is None
        and conf.invalidated_at is None
        and conf.status in ("issued", "first_confirmed", "ready_to_place")
        and _as_utc(conf.expires_at) <= now
    ):
        conf.status = "expired"
        db.commit()
        db.refresh(conf)
    return _to_status_response(conf)


def place_order_with_confirmation(
    db: Session,
    user: User,
    *,
    confirmation_id: uuid.UUID,
    raw_secret: str,
    idempotency_key: str | None = None,
    customer_lat: float | None = None,
    customer_lng: float | None = None,
) -> OrderResponse:
    """Atomically verify, consume confirmation once, and create the placed order."""
    conf = _verify_owned_confirmation(db, user, confirmation_id, raw_secret)
    _assert_not_expired_or_terminal(db, conf)

    required = 2 if conf.requires_double_confirm else 1
    if conf.status != "ready_to_place" or conf.confirmation_count < required:
        raise AppException(
            message=(
                f"Order requires {required} explicit confirmation step(s) before placement."
            ),
            status_code=status.HTTP_409_CONFLICT,
            error_code="confirmation_incomplete",
        )

    cart, rest, items, current_total = _revalidate_snapshot(db, user, conf)

    now = datetime.now(timezone.utc)
    # Atomic conditional UPDATE: database is the final authority for single-use
    consume_result = db.execute(
        update(Confirmation)
        .where(
            Confirmation.id == conf.id,
            Confirmation.user_id == user.id,
            Confirmation.status == "ready_to_place",
            Confirmation.consumed_at.is_(None),
            Confirmation.invalidated_at.is_(None),
        )
        .values(status="consumed", consumed_at=now)
    )
    if consume_result.rowcount != 1:
        db.rollback()
        raise AppException(
            message="Confirmation could not be consumed (already used or concurrent request).",
            status_code=status.HTTP_409_CONFLICT,
            error_code="confirmation_already_consumed",
        )

    max_prep = max(dish.prep_minutes for dish, _ in items)
    eta = estimate_delivery_eta(
        restaurant_lat=rest.lat,
        restaurant_lng=rest.lng,
        city=rest.city,
        prep_minutes=max_prep,
        customer_lat=customer_lat,
        customer_lng=customer_lng,
    )

    idem_key = idempotency_key or f"conf-{conf.id}"
    order = Order(
        user_id=user.id,
        restaurant_id=rest.id,
        confirmation_id=conf.id,
        idempotency_key=idem_key,
        status="placed",
        subtotal_inr=current_total,
        total_inr=current_total,
        delivery_address=conf.delivery_address,
        estimated_eta_minutes=eta.total_eta_minutes,
        eta_is_estimated=eta.eta_is_estimated,
    )
    try:
        db.add(order)
        db.flush()

        for dish, qty in sorted(items, key=lambda pair: pair[0].id):
            db.add(
                OrderItem(
                    order_id=order.id,
                    dish_id=dish.id,
                    dish_name_snapshot=dish.name,
                    quantity=qty,
                    unit_price_inr=dish.price,
                    line_total_inr=dish.price * qty,
                )
            )

        db.execute(
            update(Confirmation)
            .where(Confirmation.id == conf.id)
            .values(order_id=order.id)
        )
        cart.status = "checked_out"
        db.add(
            OrderEvent(
                order_id=order.id,
                user_id=user.id,
                event_type="order_placed",
                payload={
                    "status": "placed",
                    "confirmation_id": str(conf.id),
                    "total_inr": current_total,
                    "eta_minutes": eta.total_eta_minutes,
                    "eta_is_estimated": eta.eta_is_estimated,
                },
            )
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AppException(
            message="Order creation conflicted with an existing order.",
            status_code=status.HTTP_409_CONFLICT,
            error_code="order_conflict",
        ) from exc
    except Exception:
        db.rollback()
        raise

    db.refresh(order)
    return _serialize_order(db, order)
