"""Per-invocation authenticated database session context for MCP tools."""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager

from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.mcp.auth import get_mcp_session_factory, mcp_bearer_token_ctx
from app.models.user import User
from app.services.auth_service import resolve_authenticated_user


@contextmanager
def open_authenticated_mcp_context() -> Generator[tuple[Session, User], None, None]:
    """Open a fresh isolated DB session and resolve the verified User for this call."""
    raw_token = mcp_bearer_token_ctx.get()
    if not raw_token:
        raise AppException(
            message="Missing bearer token for MCP tool invocation.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="missing_token",
        )

    session_factory = get_mcp_session_factory()
    db = session_factory()
    try:
        user = resolve_authenticated_user(db, raw_token)
        yield db, user
    finally:
        db.close()
