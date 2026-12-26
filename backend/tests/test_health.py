"""Application startup and health endpoint tests."""

from __future__ import annotations

import json
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.services.health_service import build_health_report


def test_health_endpoint_when_db_connected(client: TestClient) -> None:
    with patch(
        "app.services.health_service.check_database_connection",
        return_value={"status": "connected", "dialect": "postgresql"},
    ):
        response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert "X-Request-ID" in response.headers
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["database"] == {"status": "connected", "dialect": "postgresql"}
    assert payload["environment"] == "test"


def test_health_endpoint_when_db_unavailable(client: TestClient) -> None:
    with patch(
        "app.services.health_service.check_database_connection",
        return_value={"status": "unavailable", "dialect": "postgresql"},
    ):
        response = client.get("/api/v1/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "degraded"
    assert payload["database"]["status"] == "unavailable"


def test_health_response_never_leaks_secrets_or_db_url(
    test_settings: Settings,
) -> None:
    secret_db_url = "postgresql+psycopg://supersecretuser:supersecretpass@db.internal:5432/prod"
    cfg = test_settings.model_copy(
        update={
            "database_url": secret_db_url,
            "app_secret_key": "ULTRA_SECRET_APP_KEY_DO_NOT_LEAK",
            "supabase_service_role_key": "ULTRA_SECRET_SUPABASE_ROLE_KEY",
            "gemini_api_key": "ULTRA_SECRET_GEMINI_KEY",
            "deepseek_api_key": "ULTRA_SECRET_DEEPSEEK_KEY",
        }
    )
    with patch(
        "app.services.health_service.check_database_connection",
        return_value={"status": "unavailable", "dialect": "postgresql"},
    ):
        report = build_health_report(cfg)
    serialized = json.dumps(report.model_dump(mode="json"))

    for forbidden in (
        "supersecretuser",
        "supersecretpass",
        "db.internal",
        "ULTRA_SECRET_APP_KEY_DO_NOT_LEAK",
        "ULTRA_SECRET_SUPABASE_ROLE_KEY",
        "ULTRA_SECRET_GEMINI_KEY",
        "ULTRA_SECRET_DEEPSEEK_KEY",
        "postgresql://",
        "postgresql+psycopg2://",
    ):
        assert forbidden not in serialized


def test_health_service_reports_real_sqlite_connectivity(
    test_settings: Settings, sqlite_engine
) -> None:
    report = build_health_report(test_settings, engine=sqlite_engine)
    assert report.status == "ok"
    assert report.database.status == "connected"
    assert report.database.dialect == "sqlite"
