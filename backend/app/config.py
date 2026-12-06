"""Application configuration loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Runtime settings for the FastAPI backend."""

    model_config = SettingsConfigDict(
        env_file=(".env", str(BASE_DIR / ".env"), str(BASE_DIR.parent / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AI Resume Analyzer API"
    app_version: str = "1.0.0"
    app_env: str = "development"
    backend_host: str = "127.0.0.1"
    backend_port: int = 8000
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Database: Supabase PostgreSQL URL in production; SQLite dev fallback when empty
    database_url: str = ""

    # Supabase Auth configuration
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str = ""

    # Local dev authentication fallback (used only when Supabase Auth is not configured)
    local_auth_secret: str = "local-dev-secret-change-in-production-32bytes"
    allow_local_dev_auth: bool = True
    access_token_expire_minutes: int = 60 * 24

    # NLP & PDF extraction settings
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    spacy_model_name: str = "en_core_web_sm"
    enable_semantic_embeddings: bool = True
    max_upload_size_mb: int = Field(default=10, ge=1, le=25)

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def effective_database_url(self) -> str:
        if self.database_url.strip():
            url = self.database_url.strip()
            if url.startswith("postgres://"):
                return url.replace("postgres://", "postgresql+psycopg://", 1)
            if url.startswith("postgresql://") and "+psycopg" not in url:
                return url.replace("postgresql://", "postgresql+psycopg://", 1)
            return url
        data_dir = BASE_DIR / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{(data_dir / 'resume_analyzer_dev.db').as_posix()}"

    @property
    def is_postgres(self) -> bool:
        return self.effective_database_url.startswith("postgresql")

    @property
    def is_supabase_auth_enabled(self) -> bool:
        return bool(self.supabase_url.strip() and self.supabase_anon_key.strip())


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
