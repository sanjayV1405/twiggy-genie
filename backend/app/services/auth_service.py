"""Authentication, profile management, and evaluator token services."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.core.security import (
    generate_opaque_token,
    hash_access_token,
    hash_password,
    verify_password,
)
from app.models.auth import AccessToken
from app.models.user import User, UserProfile
from app.schemas.auth import (
    AuthTokenResponse,
    EvalTokenRequest,
    EvalTokenResponse,
    LoginRequest,
    ProfileResponse,
    ProfileUpdateRequest,
    RegisterRequest,
)

DEFAULT_TOKEN_TTL_HOURS = 24
EVAL_TOKEN_TTL_HOURS = 24


def _as_utc(dt: datetime) -> datetime:
    """Normalize naive SQLite timestamps to UTC-aware datetimes."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _issue_bearer_token(
    db: Session,
    user_id: uuid.UUID,
    label: str,
    ttl_hours: int = DEFAULT_TOKEN_TTL_HOURS,
    scopes: list[str] | None = None,
) -> tuple[str, datetime]:
    """Generate a cryptographically secure token and persist ONLY its SHA-256 hash."""
    raw_token = generate_opaque_token(32)
    expires_at = datetime.now(timezone.utc) + timedelta(hours=ttl_hours)
    record = AccessToken(
        user_id=user_id,
        token_hash=hash_access_token(raw_token),
        label=label,
        scopes=scopes or ["read", "cart", "order"],
        expires_at=expires_at,
    )
    db.add(record)
    db.flush()
    return raw_token, expires_at


def register_user(db: Session, payload: RegisterRequest) -> AuthTokenResponse:
    existing = db.scalar(select(User).where(User.email == payload.email))
    if existing is not None:
        raise AppException(
            message="An account with this email already exists.",
            status_code=status.HTTP_409_CONFLICT,
            error_code="email_already_registered",
        )

    user = User(
        email=payload.email,
        display_name=payload.display_name.strip(),
        password_hash=hash_password(payload.password),
        role="customer",
        is_active=True,
    )
    db.add(user)
    db.flush()

    profile = UserProfile(
        user_id=user.id,
        diet=payload.diet,
        allergens=payload.allergens,
        city=payload.city.strip(),
        default_address=payload.default_address.strip()
        if payload.default_address
        else None,
        budget_inr=payload.budget_inr,
    )
    db.add(profile)
    raw_token, expires_at = _issue_bearer_token(db, user.id, label="register")
    db.commit()
    return AuthTokenResponse(access_token=raw_token, expires_at=expires_at)


def login_user(db: Session, payload: LoginRequest) -> AuthTokenResponse:
    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None or not user.is_active or not verify_password(
        payload.password, user.password_hash
    ):
        raise AppException(
            message="Invalid email or password.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="invalid_credentials",
        )

    raw_token, expires_at = _issue_bearer_token(db, user.id, label="login")
    db.commit()
    return AuthTokenResponse(access_token=raw_token, expires_at=expires_at)


def resolve_authenticated_user(db: Session, raw_token: str) -> User:
    """Resolve a bearer token to one active verified User or raise 401."""
    if not raw_token or len(raw_token) < 16:
        raise AppException(
            message="Invalid authentication token.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="invalid_token",
        )

    token_hash = hash_access_token(raw_token)
    token_row = db.scalar(
        select(AccessToken).where(AccessToken.token_hash == token_hash)
    )
    if token_row is None or token_row.revoked_at is not None:
        raise AppException(
            message="Invalid or revoked authentication token.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="invalid_token",
        )

    now = datetime.now(timezone.utc)
    if _as_utc(token_row.expires_at) <= now:
        raise AppException(
            message="Authentication token has expired.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="token_expired",
        )

    user = db.get(User, token_row.user_id)
    if user is None or not user.is_active:
        raise AppException(
            message="User account is inactive or unavailable.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="user_inactive",
        )

    token_row.last_used_at = now
    db.commit()
    return user


def _build_profile_response(user: User, profile: UserProfile) -> ProfileResponse:
    return ProfileResponse(
        user_id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=user.role,
        diet=profile.diet,  # type: ignore[arg-type]
        allergens=list(profile.allergens or []),
        city=profile.city,
        default_address=profile.default_address,
        budget_inr=profile.budget_inr,
    )


def get_user_profile(db: Session, user: User) -> ProfileResponse:
    profile = db.get(UserProfile, user.id)
    if profile is None:
        raise AppException(
            message="User profile not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="profile_not_found",
        )
    return _build_profile_response(user, profile)


def update_user_profile(
    db: Session,
    user: User,
    payload: ProfileUpdateRequest,
) -> ProfileResponse:
    profile = db.get(UserProfile, user.id)
    if profile is None:
        raise AppException(
            message="User profile not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="profile_not_found",
        )

    if payload.display_name is not None:
        user.display_name = payload.display_name.strip()
    if payload.diet is not None:
        profile.diet = payload.diet
    if payload.allergens is not None:
        profile.allergens = payload.allergens
    if payload.city is not None:
        profile.city = payload.city.strip()
    if payload.default_address is not None:
        profile.default_address = payload.default_address.strip() or None
    if payload.budget_inr is not None:
        profile.budget_inr = payload.budget_inr

    db.commit()
    db.refresh(user)
    db.refresh(profile)
    return _build_profile_response(user, profile)


def issue_eval_token(db: Session, payload: EvalTokenRequest) -> EvalTokenResponse:
    """Create a fresh isolated evaluator user and return exact {"token": ...}."""
    eval_uid = uuid.uuid4()
    user = User(
        id=eval_uid,
        email=f"eval-{eval_uid}@twiggy-eval.local",
        display_name="Evaluator User",
        password_hash=None,
        role="eval",
        is_active=True,
    )
    db.add(user)
    db.flush()

    profile = UserProfile(
        user_id=user.id,
        diet=payload.diet,
        allergens=payload.allergens,
        city=payload.city.strip(),
        # Store exact INR budget with zero conversion
        budget_inr=payload.budget,
    )
    db.add(profile)

    raw_token, _ = _issue_bearer_token(
        db,
        user.id,
        label="eval-token",
        ttl_hours=EVAL_TOKEN_TTL_HOURS,
    )
    db.commit()
    return EvalTokenResponse(token=raw_token)
