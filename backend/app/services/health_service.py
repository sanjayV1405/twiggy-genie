"""Health check service reporting application and database status separately."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Engine

from app.core.config import Settings
from app.database.session import check_database_connection
from app.schemas.health import DatabaseHealth, HealthResponse


def build_health_report(
    settings: Settings,
    engine: Engine | None = None,
) -> HealthResponse:
    """Compute sanitized application and database health status."""
    db_info = check_database_connection(engine)
    db_health = DatabaseHealth(
        status=db_info["status"],  # type: ignore[arg-type]
        dialect=db_info["dialect"],
    )
    app_status = "ok" if db_health.status == "connected" else "degraded"
    return HealthResponse(
        status=app_status,
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        timestamp=datetime.now(timezone.utc),
        database=db_health,
    )
