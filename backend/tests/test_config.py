"""Configuration validation tests."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_valid_settings_defaults(test_settings: Settings) -> None:
    assert test_settings.app_env == "test"
    assert test_settings.api_v1_prefix == "/api/v1"
    assert test_settings.cors_origins_list == [
        "http://localhost:3000",
        "http://testserver",
    ]


def test_invalid_database_url_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(database_url="mysql://user:pass@localhost/db")


def test_invalid_api_prefix_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(api_v1_prefix="api/v1")


def test_short_secret_key_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(app_secret_key="too-short")


def test_invalid_app_env_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(app_env="invalid-env")  # type: ignore[arg-type]


def test_cors_origins_parsed_and_trimmed() -> None:
    cfg = Settings(cors_origins=" http://localhost:3000 , https://example.com , ")
    assert cfg.cors_origins_list == ["http://localhost:3000", "https://example.com"]


def test_production_rejects_default_or_short_secret_key() -> None:
    with pytest.raises(ValidationError):
        Settings(app_env="production")
    with pytest.raises(ValidationError):
        Settings(app_env="production", app_secret_key="a" * 31)
    with pytest.raises(ValidationError):
        Settings(
            app_env="production",
            app_secret_key="replace_with_a_strong_random_secret_min_32_chars",
        )


def test_production_accepts_strong_secret_key() -> None:
    cfg = Settings(
        app_env="production",
        app_secret_key="k" * 48,
    )
    assert cfg.app_env == "production"
