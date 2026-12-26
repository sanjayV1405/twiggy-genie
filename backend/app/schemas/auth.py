"""Pydantic v2 schemas for authentication, user profiles, and evaluator tokens."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

DietType = Literal["veg", "jain", "eggetarian", "nonveg"]


def _normalize_email(value: str) -> str:
    cleaned = value.strip().lower()
    if "@" not in cleaned or "." not in cleaned.split("@", 1)[-1]:
        raise ValueError("Invalid email address")
    return cleaned


def _normalize_allergens(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in values:
        cleaned = item.strip().lower()
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            result.append(cleaned)
    return result


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=5, max_length=254)
    display_name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=8, max_length=128)
    diet: DietType = "veg"
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(default="Bengaluru", min_length=1, max_length=100)
    default_address: str | None = Field(default=None, max_length=500)
    budget_inr: int | None = Field(default=None, gt=0)

    _check_email = field_validator("email")(_normalize_email)
    _check_allergens = field_validator("allergens")(_normalize_allergens)


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=1, max_length=128)

    _check_email = field_validator("email")(_normalize_email)


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_at: datetime


class ProfileResponse(BaseModel):
    user_id: uuid.UUID
    email: str
    display_name: str
    role: str
    diet: DietType
    allergens: list[str]
    city: str
    default_address: str | None = None
    budget_inr: int | None = None


class ProfileUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    diet: DietType | None = None
    allergens: list[str] | None = None
    city: str | None = Field(default=None, min_length=1, max_length=100)
    default_address: str | None = Field(default=None, max_length=500)
    budget_inr: int | None = Field(default=None, gt=0)

    @field_validator("allergens")
    @classmethod
    def _clean_allergens(cls, v: list[str] | None) -> list[str] | None:
        return _normalize_allergens(v) if v is not None else None


class EvalTokenRequest(BaseModel):
    """Exact competition contract for POST /api/eval/token."""

    model_config = ConfigDict(extra="forbid")

    diet: DietType
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(min_length=1, max_length=100)
    budget: int | None = Field(default=None, gt=0)

    _check_allergens = field_validator("allergens")(_normalize_allergens)


class EvalTokenResponse(BaseModel):
    """Exact competition response contract for POST /api/eval/token."""

    token: str
