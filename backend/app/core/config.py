"""Application configuration.

All settings come from environment variables (or backend/.env). Every value
has a local-dev default so `uvicorn app.main:app` boots with zero setup:
SQLite database, on-disk file storage, and a deterministic mock LLM provider.
Adding ANTHROPIC_API_KEY / OPENAI_API_KEY upgrades the AI layer in place.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "PrecisionOS"
    environment: str = "development"  # development | production
    database_url: str = "sqlite+aiosqlite:///./precisionos.db"

    jwt_secret: str = "dev-secret-do-not-use-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7  # 7 days

    anthropic_api_key: str = ""
    openai_api_key: str = ""
    anthropic_model: str = "claude-sonnet-5"
    openai_model: str = "gpt-4o"
    # Any OpenAI-compatible endpoint: Ollama (http://localhost:11434/v1),
    # Groq, OpenRouter, Gemini's compat endpoint, etc. Enables free/local LLMs.
    openai_base_url: str = ""

    storage_dir: str = "./storage"
    vector_dir: str = "./vectorstore"
    cors_origins: str = "http://localhost:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def storage_path(self) -> Path:
        p = Path(self.storage_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def vector_path(self) -> Path:
        p = Path(self.vector_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p


@lru_cache
def get_settings() -> Settings:
    return Settings()


def assert_production_safe(settings: Settings) -> None:
    """Refuse to boot a production deployment with dev-grade security settings."""
    if settings.environment != "production":
        return
    problems = []
    if settings.jwt_secret == "dev-secret-do-not-use-in-production" or len(settings.jwt_secret) < 32:
        problems.append("JWT_SECRET must be a random value of at least 32 characters")
    if "*" in settings.cors_origins:
        problems.append("CORS_ORIGINS must not contain '*'")
    if settings.database_url.startswith("sqlite"):
        problems.append("DATABASE_URL must point to PostgreSQL, not SQLite")
    if problems:
        raise RuntimeError("Unsafe production configuration: " + "; ".join(problems))
