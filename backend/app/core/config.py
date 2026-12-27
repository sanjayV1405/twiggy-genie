"""Environment-based application configuration using Pydantic Settings v2."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed, validated configuration loaded from environment variables / `.env`."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = Field(default="Twiggy Genie API", description="Public API name")
    app_version: str = Field(default="0.2.0", description="Application semantic version")
    app_env: Literal["development", "test", "staging", "production"] = Field(
        default="development"
    )
    app_secret_key: str = Field(
        default="dev-only-insecure-secret-change-me-32chars",
        min_length=16,
        description="Server-side secret key (must be overridden in staging/production)",
    )
    api_v1_prefix: str = Field(default="/api/v1")
    debug: bool = Field(default=False)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO"
    )

    # CORS
    cors_origins: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000",
        description="Comma-separated allowed CORS origins",
    )

    # Database / Supabase
    database_url: str = Field(
        default="postgresql+psycopg://postgres:postgres@localhost:5432/twiggy_genie",
        description="SQLAlchemy PostgreSQL connection URI",
    )
    db_pool_size: int = Field(default=5, ge=1, le=50)
    db_max_overflow: int = Field(default=10, ge=0, le=100)
    db_pool_timeout: int = Field(default=10, ge=1, le=120)
    db_echo: bool = Field(default=False)

    supabase_url: str | None = Field(default=None)
    supabase_anon_key: str | None = Field(default=None)
    supabase_service_role_key: str | None = Field(default=None)

    # AI model keys & settings (backend-only; never exposed to frontend)
    gemini_api_key: str | None = Field(default=None)
    gemini_model: str = Field(default="gemini-3-flash-preview")
    deepseek_api_key: str | None = Field(default=None)
    deepseek_model: str = Field(default="deepseek-chat")
    deepseek_base_url: str = Field(default="https://api.deepseek.com")
    llm_timeout_seconds: float = Field(default=30.0, gt=0, le=120)
    llm_max_retries: int = Field(default=1, ge=0, le=3)

    # Agent / MCP integration
    mcp_server_url: str = Field(default="http://127.0.0.1:8000/mcp")
    agent_max_tool_steps: int = Field(default=6, ge=1, le=15)
    agent_max_history_messages: int = Field(default=20, ge=2, le=100)

    @field_validator("api_v1_prefix")
    @classmethod
    def validate_api_prefix(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned.startswith("/"):
            raise ValueError("API_V1_PREFIX must start with '/'")
        return cleaned.rstrip("/") or "/api/v1"

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        cleaned = value.strip()
        allowed_schemes = (
            "postgresql://",
            "postgresql+psycopg://",
            "postgresql+psycopg2://",
            "sqlite://",
            "sqlite+pysqlite://",
        )
        if not cleaned.startswith(allowed_schemes):
            raise ValueError(
                "DATABASE_URL must use a supported PostgreSQL or SQLite scheme"
            )
        return cleaned

    @model_validator(mode="after")
    def validate_production_secret(self) -> "Settings":
        if self.app_env == "production":
            key = self.app_secret_key.strip()
            if (
                len(key) < 32
                or key == "dev-only-insecure-secret-change-me-32chars"
                or key.lower().startswith("replace")
            ):
                raise ValueError(
                    "APP_SECRET_KEY must be a non-default secret of at least 32 characters in production"
                )
        return self

    @property
    def cors_origins_list(self) -> list[str]:
        origins = [o.strip() for o in self.cors_origins.split(",") if o.strip()]
        return origins or ["http://localhost:3000"]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings instance (override in FastAPI DI for tests)."""
    return Settings()
