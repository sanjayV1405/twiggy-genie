"""Health endpoint routes under /api/v1."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies import Settings, get_settings
from app.schemas.health import HealthResponse
from app.services.health_service import build_health_report

router = APIRouter(tags=["health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Application and database health check",
)
def health_check(
    settings: Settings = Depends(get_settings),
) -> HealthResponse:
    """Report application status and database connectivity separately.

    Returns 200 with ``status='ok'`` when connected or ``status='degraded'``
    when the database is unreachable, without leaking credentials or URLs.
    """
    return build_health_report(settings)
