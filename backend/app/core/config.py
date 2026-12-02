"""
core/config.py — Application settings.

Reads values from backend/.env (via pydantic-settings) and exposes them as a
typed, importable `settings` object. Every other module imports:

    from app.core.config import settings
"""

from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application configuration loaded from the .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",          # relative to the working directory (backend/)
        env_file_encoding="utf-8",
        extra="ignore",           # ignore unknown keys in .env
    )

    # --- General ---------------------------------------------------------
    project_name: str = "Stayscape Alwar"
    environment: str = "demo"
    demo_mode: bool = True        # college demo: simulated payments & sample data

    # --- Database (PostgreSQL) -------------------------------------------
    database_url: str = "postgresql+psycopg://stayscape:stayscape@localhost:5432/stayscape_alwar"

    @field_validator("database_url", mode="after")
    @classmethod
    def _normalize_db_url(cls, v: str) -> str:
        """Cloud providers (Render etc.) hand out `postgres://…` URLs and we
        need the psycopg driver explicitly (psycopg2 is not installed)."""
        if v.startswith("postgres://"):
            v = "postgresql+psycopg://" + v[len("postgres://"):]
        elif v.startswith("postgresql://"):
            v = "postgresql+psycopg://" + v[len("postgresql://"):]
        return v

    # --- Authentication (JWT) --------------------------------------------
    jwt_secret: str = "insecure-default-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 10080  # 7 days

    # --- CORS ------------------------------------------------------------
    cors_origins: str = "http://localhost:8000,http://127.0.0.1:8000"

    @property
    def cors_origin_list(self) -> list[str]:
        """CORS origins as a list (env value is comma-separated)."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Cached settings accessor (one instance per process)."""
    return Settings()


settings = get_settings()
