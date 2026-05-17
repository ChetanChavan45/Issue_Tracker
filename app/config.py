"""
app/config.py

Application settings loaded from environment variables using pydantic-settings.
A single Settings instance is created at startup and reused via get_settings().
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    All configurable values come from the .env file (or real env vars).
    pydantic-settings automatically reads and validates them.
    """

    # ── Application ──────────────────────────────────────────────────
    APP_NAME: str = "Issue Tracker API"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False

    # ── Database ─────────────────────────────────────────────────────
    DATABASE_URL: str  # required — no default

    # ── JWT Authentication ────────────────────────────────────────────
    SECRET_KEY: str           # required — no default
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # Tell pydantic-settings to read from the .env file in the project root
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )


@lru_cache
def get_settings() -> Settings:
    """
    Return the singleton Settings instance.
    Cached so the .env file is only read once per process.

    Usage (in any module):
        from app.config import get_settings
        settings = get_settings()
    """
    return Settings()
