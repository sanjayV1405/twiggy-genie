"""FastAPI application entry point for Twiggy Genie (Phase 02 Foundation)."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.eval import router as eval_router
from app.api.v1.router import api_v1_router
from app.core.config import Settings, get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.mcp.auth import MCPBearerAuthMiddleware
from app.mcp.server import create_mcp_server
from app.middleware.request_context import RequestContextMiddleware

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Application factory supporting isolated configuration in tests."""
    cfg = settings or get_settings()
    configure_logging(cfg.log_level)

    # Build a fresh official MCP Streamable HTTP server per app instance
    mcp = create_mcp_server()
    mcp_app = mcp.streamable_http_app()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        logger.info(
            "Starting %s v%s (%s)",
            cfg.app_name,
            cfg.app_version,
            cfg.app_env,
        )
        async with mcp.session_manager.run():
            yield
        logger.info("Shutting down %s", cfg.app_name)

    application = FastAPI(
        title=cfg.app_name,
        version=cfg.app_version,
        debug=cfg.debug,
        openapi_url=f"{cfg.api_v1_prefix}/openapi.json",
        docs_url="/docs" if cfg.app_env != "production" else None,
        redoc_url="/redoc" if cfg.app_env != "production" else None,
        lifespan=lifespan,
    )

    # Dependency override when explicit settings are supplied (e.g. tests)
    if settings is not None:
        application.dependency_overrides[get_settings] = lambda: cfg

    # Middleware (outermost bearer auth protects all /mcp requests per call)
    application.add_middleware(MCPBearerAuthMiddleware)
    application.add_middleware(RequestContextMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Centralized exception handling
    register_exception_handlers(application)

    # Versioned routes
    application.include_router(api_v1_router, prefix=cfg.api_v1_prefix)
    # Exact competition evaluator contract: POST /api/eval/token
    application.include_router(eval_router)
    # Official MCP Streamable HTTP endpoint: POST/GET/DELETE /mcp
    application.router.routes.extend(mcp_app.routes)

    return application


app = create_app()
