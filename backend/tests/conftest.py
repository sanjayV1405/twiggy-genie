"""Shared pytest fixtures using isolated SQLite test databases."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.pool import StaticPool

from app.core.config import Settings
from app.database.base import Base
from app.main import create_app
import app.models  # noqa: F401  (register all tables on Base.metadata)


@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    except Exception:
        pass
    finally:
        cursor.close()


@pytest.fixture
def test_settings() -> Settings:
    """Isolated settings fixture with no real secrets."""
    return Settings(
        app_env="test",
        app_name="Twiggy Genie Test API",
        app_secret_key="test-secret-key-not-for-production-use",
        database_url="sqlite:///:memory:",
        cors_origins="http://localhost:3000,http://testserver",
        log_level="WARNING",
    )


@pytest.fixture
def sqlite_engine() -> Engine:
    """Clean in-memory SQLite engine with full schema applied."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def client(test_settings: Settings) -> TestClient:
    """FastAPI TestClient using isolated test configuration."""
    app = create_app(settings=test_settings)
    with TestClient(app) as test_client:
        yield test_client
