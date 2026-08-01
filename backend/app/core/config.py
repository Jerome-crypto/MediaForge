"""Typed application settings.

Pydantic-settings reads from the environment (and an optional `.env` file in
the backend root). Every MediaForge-specific variable is namespaced
`MEDIAFORGE_*`; legacy `PARKA_*` keys are intentionally not honoured.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ---- App ----
    app_env: Literal["development", "test", "production"] = "development"
    app_name: str = "MediaForge"
    app_version: str = "0.1.0"

    # ---- API ----
    api_host: str = "0.0.0.0"
    api_port: int = 5000
    client_url: str = "http://localhost:5173"
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://localhost:4173"]
    )

    # ---- Database ----
    database_url: str = (
        "postgresql+asyncpg://mediaforge:mediaforge@localhost:5432/mediaforge"
    )
    database_url_sync: str = (
        "postgresql://mediaforge:mediaforge@localhost:5432/mediaforge"
    )
    db_echo: bool = False
    db_pool_size: int = 10
    db_max_overflow: int = 5

    # ---- Redis / Dramatiq ----
    redis_url: str = "redis://localhost:6379/0"

    # ---- MinIO ----
    minio_endpoint: str = "localhost:9000"
    minio_public_endpoint: str = "localhost:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_region: str = "us-east-1"
    minio_secure: bool = False

    # ---- JWT ----
    jwt_secret: str = "change-me"
    jwt_refresh_secret: str = "change-me-too"
    jwt_expires_in: str = "15m"
    jwt_refresh_expires_in: str = "7d"
    jwt_algorithm: str = "HS256"

    # ---- SMTP ----
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    smtp_user: str = ""
    smtp_pass: str = ""
    smtp_from: str = "MediaForge <no-reply@mediaforge.local>"
    smtp_tls: bool = False

    # ---- Cloud Open-Source LLM Provider ----
    llm_provider_type: Literal["groq", "openai_compatible", "huggingface", "ollama"] = "groq"
    llm_api_key: str = ""
    llm_base_url: str = "https://api.groq.com/openai/v1"
    llm_model: str = "llama-3.3-70b-versatile"
    groq_api_key: str = ""

    # ---- Ollama ----
    ollama_base_url: str = "http://localhost:11434"
    ollama_default_model: str = "qwen3"
    ollama_timeout_s: int = 300

    # ---- Whisper ----
    whisper_provider: Literal["groq", "local"] = "groq"
    whisper_model: str = "small"
    whisper_device: str = "auto"
    whisper_compute_type: str = "int8"

    # ---- TTS / Voice Studio ----
    tts_default_engine: str = "kokoro"
    kokoro_base_url: str = ""
    kokoro_binary: str = ""
    piper_binary: str = ""
    piper_voices_dir: str = ""

    # ---- Vision ----
    tesseract_cmd: str = ""

    # ---- Logging ----
    log_level: str = "INFO"
    log_json: bool = True

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _parse_cors_origins(cls, value: object) -> list[str]:
        if isinstance(value, str):
            return [v.strip() for v in value.split(",") if v.strip()]
        return value  # type: ignore[return-value]

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()