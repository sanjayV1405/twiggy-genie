"""Authenticated cart routes under /api/v1."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.commerce import (
    CartItemAddRequest,
    CartItemUpdateRequest,
    CartResponse,
)
from app.services.cart_service import (
    add_item_to_cart,
    get_user_cart,
    remove_cart_item,
    update_cart_item_quantity,
)

router = APIRouter(prefix="/cart", tags=["cart"])


@router.get("", response_model=CartResponse, summary="Get authenticated user's active cart")
def read_cart(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CartResponse:
    return get_user_cart(db, current_user)


@router.post("/items", response_model=CartResponse, summary="Add a dish to the active cart")
def add_cart_item(
    payload: CartItemAddRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CartResponse:
    return add_item_to_cart(
        db,
        current_user,
        dish_id=payload.dish_id,
        quantity=payload.quantity,
    )


@router.patch(
    "/items/{dish_id}",
    response_model=CartResponse,
    summary="Update dish quantity in the active cart",
)
def update_cart_item(
    dish_id: str,
    payload: CartItemUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CartResponse:
    return update_cart_item_quantity(
        db,
        current_user,
        dish_id=dish_id,
        quantity=payload.quantity,
    )


@router.delete(
    "/items/{dish_id}",
    response_model=CartResponse,
    summary="Remove a dish from the active cart",
)
def delete_cart_item(
    dish_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CartResponse:
    return remove_cart_item(db, current_user, dish_id=dish_id)
