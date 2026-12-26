"""Reusable FastAPI dependency injection providers."""

from __future__ import annotations

from fastapi import Depends, Header, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import AppException
from app.database.session import get_db
from app.models.user import User
from app.services.auth_service import resolve_authenticated_user


def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    """Extract and verify bearer token, resolving to a single active User."""
    if not authorization:
        raise AppException(
            message="Missing Authorization header.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="missing_token",
        )
    parts = authorization.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
        raise AppException(
            message="Authorization header must use Bearer scheme.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="invalid_auth_scheme",
        )
    return resolve_authenticated_user(db, parts[1].strip())


__all__ = ["get_settings", "get_db", "get_current_user", "Settings"]
