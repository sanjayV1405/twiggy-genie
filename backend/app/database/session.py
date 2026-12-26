"""SQLAlchemy engine factory, session management, and safe connectivity probe."""

from __future__ import annotations

import logging
from collections.abc import Generator
from functools import lru_cache
from typing import Any

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


def build_engine(settings: Settings) -> Engine:
    """Create a SQLAlchemy 2.x engine configured for PostgreSQL or SQLite."""
    url = settings.database_url
    kwargs: dict[str, Any] = {
        "echo": settings.db_echo,
        "pool_pre_ping": True,
        "future": True,
    }
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    else:
        kwargs["pool_size"] = settings.db_pool_size
        kwargs["max_overflow"] = settings.db_max_overflow
        kwargs["pool_timeout"] = settings.db_pool_timeout
    return create_engine(url, **kwargs)


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """Return the cached default database engine."""
    return build_engine(get_settings())


def get_session_factory(engine: Engine | None = None) -> sessionmaker[Session]:
    """Build a sessionmaker bound to the supplied or default engine."""
    return sessionmaker(
        bind=engine or get_engine(),
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
    )


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped SQLAlchemy session."""
    session_factory = get_session_factory()
    db = session_factory()
    try:
        yield db
    finally:
        db.close()


def check_database_connection(engine: Engine | None = None) -> dict[str, str]:
    """Probe database connectivity without exposing URLs or credentials."""
    target = engine or get_engine()
    try:
        with target.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "connected", "dialect": target.dialect.name}
    except SQLAlchemyError as exc:
        logger.warning("Database connectivity check failed: %s", type(exc).__name__)
        return {"status": "unavailable", "dialect": target.dialect.name}
    except Exception as exc:  # pragma: no cover - defensive guard
        logger.warning("Unexpected DB check failure: %s", type(exc).__name__)
        return {"status": "unavailable", "dialect": "unknown"}
