"""Per-request bearer authentication middleware and ContextVar for MCP."""

from __future__ import annotations

import logging
from contextvars import ContextVar

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.exceptions import AppException
from app.database.session import get_session_factory
from app.services.auth_service import resolve_authenticated_user

logger = logging.getLogger(__name__)

# Request-scoped token ContextVar (never global mutable user state)
mcp_bearer_token_ctx: ContextVar[str | None] = ContextVar(
    "mcp_bearer_token", default=None
)

# Overridable session factory hook (used strictly by isolated tests)
_session_factory_override = None


def set_mcp_session_factory_override(factory) -> None:
    """Set or clear an isolated SQLAlchemy sessionmaker for MCP tests."""
    global _session_factory_override
    _session_factory_override = factory


def get_mcp_session_factory():
    """Return active SQLAlchemy sessionmaker (test override or default engine)."""
    return _session_factory_override or get_session_factory()


def extract_bearer_token(auth_header: str | None) -> str | None:
    if not auth_header:
        return None
    parts = auth_header.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    token = parts[1].strip()
    return token or None


class MCPBearerAuthMiddleware(BaseHTTPMiddleware):
    """Enforces bearer token authentication on every HTTP request to /mcp."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        if not request.url.path.startswith("/mcp"):
            return await call_next(request)

        raw_token = extract_bearer_token(request.headers.get("Authorization"))
        if not raw_token:
            return JSONResponse(
                status_code=401,
                content={
                    "error": {
                        "code": "missing_token",
                        "message": "Missing or invalid Bearer Authorization header.",
                    }
                },
            )

        # Verify token validity & expiry against DB on EVERY request (zero token logging)
        session_factory = get_mcp_session_factory()
        db = session_factory()
        try:
            resolve_authenticated_user(db, raw_token)
        except AppException as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={
                    "error": {
                        "code": exc.error_code,
                        "message": exc.message,
                    }
                },
            )
        finally:
            db.close()

        ctx_token = mcp_bearer_token_ctx.set(raw_token)
        try:
            return await call_next(request)
        finally:
            mcp_bearer_token_ctx.reset(ctx_token)
