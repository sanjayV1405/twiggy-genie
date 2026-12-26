"""Pydantic v2 schemas for Commerce API (restaurants, menus, cart, preview, orders)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

OrderStatus = Literal[
    "placed",
    "accepted",
    "preparing",
    "out_for_delivery",
    "delivered",
    "cancelled",
]


class EtaResponse(BaseModel):
    prep_minutes: int
    travel_minutes: int
    buffer_minutes: int
    total_eta_minutes: int
    distance_km: float | None = None
    eta_is_estimated: bool
    coordinate_source: str


class RestaurantSummary(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    description: str
    lat: float
    lng: float
    rating: float
    open_hours: str
    is_open: bool
    price_band: int
    estimated_eta_minutes: int
    eta_is_estimated: bool


class RestaurantListResponse(BaseModel):
    items: list[RestaurantSummary]
    total: int
    page: int
    page_size: int
    total_pages: int


class DishItem(BaseModel):
    id: str
    restaurant_id: str
    name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    price: int
    prep_minutes: int
    rating: float


class RestaurantMenuResponse(BaseModel):
    restaurant: RestaurantSummary
    dishes: list[DishItem]
    total_dishes: int
    safety_note: str = (
        "Allergen tags are derived from catalog data only; full ingredient lists "
        "and kitchen cross-contamination metadata are not available."
    )


class CartItemAddRequest(BaseModel):
    """Rejects extra fields (e.g., client-supplied price or user_id)."""

    model_config = ConfigDict(extra="forbid")

    dish_id: str = Field(min_length=1, max_length=20)
    quantity: int = Field(ge=1, le=50)


class CartItemUpdateRequest(BaseModel):
    """Rejects extra fields (e.g., client-supplied price or user_id)."""

    model_config = ConfigDict(extra="forbid")

    quantity: int = Field(ge=1, le=50)


class CartItemDetail(BaseModel):
    dish_id: str
    name: str
    quantity: int
    unit_price_inr: int
    line_total_inr: int
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    prep_minutes: int


class CartResponse(BaseModel):
    cart_id: uuid.UUID | None = None
    restaurant_id: str | None = None
    restaurant_name: str | None = None
    restaurant_is_open: bool | None = None
    version: int = 0
    items: list[CartItemDetail] = Field(default_factory=list)
    item_count: int = 0
    subtotal_inr: int = 0


class OrderPreviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    delivery_address: str | None = Field(default=None, max_length=500)
    customer_lat: float | None = Field(default=None, ge=-90, le=90)
    customer_lng: float | None = Field(default=None, ge=-180, le=180)


class OrderPreviewResponse(BaseModel):
    cart_id: uuid.UUID | None = None
    restaurant: RestaurantSummary | None = None
    items: list[CartItemDetail] = Field(default_factory=list)
    subtotal_inr: int = 0
    total_inr: int = 0
    eta: EtaResponse | None = None
    is_orderable: bool
    warnings: list[str] = Field(default_factory=list)
    rejection_reasons: list[str] = Field(default_factory=list)


class OrderItemSnapshot(BaseModel):
    dish_id: str
    dish_name_snapshot: str
    quantity: int
    unit_price_inr: int
    line_total_inr: int


class OrderEventRecord(BaseModel):
    event_type: str
    payload: dict[str, Any]
    created_at: datetime


class OrderResponse(BaseModel):
    id: uuid.UUID
    restaurant_id: str
    status: OrderStatus
    subtotal_inr: int
    total_inr: int
    delivery_address: str
    estimated_eta_minutes: int | None = None
    eta_is_estimated: bool
    placed_at: datetime
    updated_at: datetime
    items: list[OrderItemSnapshot] = Field(default_factory=list)
    events: list[OrderEventRecord] = Field(default_factory=list)


class OrderListResponse(BaseModel):
    items: list[OrderResponse]
    total: int


class OrderStatusTransitionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: OrderStatus
    note: str | None = Field(default=None, max_length=300)


class OrderCancelRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str | None = Field(default=None, max_length=300)
