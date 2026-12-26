"""Authentication and user profile routes under /api/v1."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.auth import (
    AuthTokenResponse,
    LoginRequest,
    ProfileResponse,
    ProfileUpdateRequest,
    RegisterRequest,
)
from app.services.auth_service import (
    get_user_profile,
    login_user,
    register_user,
    update_user_profile,
)

router = APIRouter(tags=["auth"])


@router.post(
    "/auth/register",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new customer account",
)
def register(
    payload: RegisterRequest,
    db: Session = Depends(get_db),
) -> AuthTokenResponse:
    return register_user(db, payload)


@router.post(
    "/auth/login",
    response_model=AuthTokenResponse,
    summary="Authenticate and issue a bearer token",
)
def login(
    payload: LoginRequest,
    db: Session = Depends(get_db),
) -> AuthTokenResponse:
    return login_user(db, payload)


@router.get(
    "/profile",
    response_model=ProfileResponse,
    summary="Get the authenticated user's profile",
)
def read_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileResponse:
    return get_user_profile(db, current_user)


@router.patch(
    "/profile",
    response_model=ProfileResponse,
    summary="Update the authenticated user's profile",
)
def patch_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileResponse:
    return update_user_profile(db, current_user, payload)
