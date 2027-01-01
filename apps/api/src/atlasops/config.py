"""Typed application settings."""
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[4] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "AtlasOps AI"
    app_env: str = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    log_level: str = "INFO"
    jwt_secret_key: str = Field(
        default="unsafe-development-secret-change-me",
        min_length=32,
        repr=False,
    )
    jwt_algorithm: Literal["HS256"] = "HS256"
    access_token_expire_minutes: int = Field(default=15, ge=1, le=60)
    refresh_token_expire_days: int = Field(default=7, ge=1, le=90)
    database_url: str = (
        "postgresql+psycopg://atlasops:change-me-local-only@localhost:5432/atlasops"
    )
    redis_url: str = "redis://localhost:6379/0"

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        """Reject the known development secret in production."""
        if self.app_env.lower() in {"production", "prod"} and (
            self.jwt_secret_key == "unsafe-development-secret-change-me"
            or self.jwt_secret_key.startswith("replace-with-")
        ):
            raise ValueError("JWT_SECRET_KEY must be set to a unique production secret")
        return self


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
