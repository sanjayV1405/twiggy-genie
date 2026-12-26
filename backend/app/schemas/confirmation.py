"""Pydantic v2 schemas for secure order confirmations and order placement."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ConfirmationStatus = Literal[
    "issued",
    "first_confirmed",
    "ready_to_place",
    "consumed",
    "expired",
    "invalidated",
]


class ConfirmationIssueRequest(BaseModel):
    """Issue a confirmation from the authenticated user's validated active cart."""

    model_config = ConfigDict(extra="forbid")

    delivery_address: str = Field(min_length=3, max_length=500)


class ConfirmationIssueResponse(BaseModel):
    """Returned ONCE on issuance (contains raw secret; never exposed on status GET)."""

    confirmation_id: uuid.UUID
    confirmation_secret: str
    status: ConfirmationStatus
    currency: Literal["INR"] = "INR"
    subtotal_inr: int
    total_inr: int
    requires_double_confirm: bool
    required_confirmations: int
    confirmation_count: int
    expires_at: datetime
    message: str


class ConfirmationActionRequest(BaseModel):
    """Explicit confirmation action bound to the secret issued on preview."""

    model_config = ConfigDict(extra="forbid")

    confirmation_secret: str = Field(min_length=16, max_length=256)


class ConfirmationStatusResponse(BaseModel):
    """Safe confirmation status payload (NEVER exposes secret or internal hashes)."""

    confirmation_id: uuid.UUID
    cart_id: uuid.UUID
    status: ConfirmationStatus
    currency: Literal["INR"] = "INR"
    subtotal_inr: int
    total_inr: int
    requires_double_confirm: bool
    required_confirmations: int
    confirmation_count: int
    first_confirmed_at: datetime | None = None
    second_confirmed_at: datetime | None = None
    expires_at: datetime
    consumed_at: datetime | None = None
    invalidated_at: datetime | None = None
    order_id: uuid.UUID | None = None


class PlaceOrderRequest(BaseModel):
    """Order placement request requiring a valid single-use confirmation."""

    model_config = ConfigDict(extra="forbid")

    confirmation_id: uuid.UUID
    confirmation_secret: str = Field(min_length=16, max_length=256)
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=128)
    customer_lat: float | None = Field(default=None, ge=-90, le=90)
    customer_lng: float | None = Field(default=None, ge=-180, le=180)
