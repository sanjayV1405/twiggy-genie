"""Order preview and lifecycle routes under /api/v1."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.commerce import (
    OrderCancelRequest,
    OrderListResponse,
    OrderPreviewRequest,
    OrderPreviewResponse,
    OrderResponse,
    OrderStatusTransitionRequest,
)
from app.schemas.confirmation import PlaceOrderRequest
from app.services.confirmation_service import place_order_with_confirmation
from app.services.order_service import (
    cancel_order,
    get_user_order,
    list_user_orders,
    preview_order,
    transition_order_status,
)

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post(
    "/preview",
    response_model=OrderPreviewResponse,
    summary="Validate the active cart and return deterministic order preview",
)
def post_order_preview(
    payload: OrderPreviewRequest = OrderPreviewRequest(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderPreviewResponse:
    return preview_order(db, current_user, payload)


@router.post(
    "",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Place an order using a valid, single-use confirmation",
)
def post_place_order(
    payload: PlaceOrderRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderResponse:
    return place_order_with_confirmation(
        db,
        current_user,
        confirmation_id=payload.confirmation_id,
        raw_secret=payload.confirmation_secret,
        idempotency_key=payload.idempotency_key,
        customer_lat=payload.customer_lat,
        customer_lng=payload.customer_lng,
    )


@router.get("", response_model=OrderListResponse, summary="List authenticated user's orders")
def read_orders(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderListResponse:
    return list_user_orders(db, current_user)


@router.get("/{order_id}", response_model=OrderResponse, summary="Get order details")
def read_order(
    order_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderResponse:
    return get_user_order(db, current_user, order_id)


@router.post(
    "/{order_id}/cancel",
    response_model=OrderResponse,
    summary="Cancel an order if permitted by lifecycle rules",
)
def post_cancel_order(
    order_id: uuid.UUID,
    payload: OrderCancelRequest = OrderCancelRequest(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderResponse:
    return cancel_order(db, current_user, order_id, reason=payload.reason)


@router.patch(
    "/{order_id}/status",
    response_model=OrderResponse,
    summary="Advance order status along allowed lifecycle transitions",
)
def patch_order_status(
    order_id: uuid.UUID,
    payload: OrderStatusTransitionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderResponse:
    return transition_order_status(
        db,
        current_user,
        order_id,
        new_status=payload.status,
        note=payload.note,
    )
