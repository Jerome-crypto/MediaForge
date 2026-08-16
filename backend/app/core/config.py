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

    # ---- Cloud Open-Source / AI LLM Provider ----
    llm_provider_type: str = "groq"
    llm_api_key: str = ""
    llm_base_url: str = "https://api.groq.com/openai/v1"
    llm_model: str = "llama-3.3-70b-versatile"
    groq_api_key: str = ""
    grok_api_key: str = ""
    openai_api_key: str = ""
    anthropic_api_key: str = ""

    # ---- Social Media Developer OAuth & Publishing Tokens ----
    linkedin_client_id: str = ""
    linkedin_client_secret: str = ""
    linkedin_access_token: str = ""
    linkedin_author_urn: str = ""
    twitter_client_id: str = ""
    twitter_client_secret: str = ""
    twitter_api_key: str = ""
    twitter_api_secret: str = ""
    twitter_access_token: str = ""
    twitter_access_token_secret: str = ""
    twitter_bearer_token: str = ""
    facebook_app_id: str = ""
    facebook_app_secret: str = ""
    facebook_page_id: str = ""
    facebook_page_access_token: str = ""
    instagram_app_id: str = ""
    instagram_app_secret: str = ""
    instagram_account_id: str = ""
    google_client_id: str = ""
    google_client_secret: str = ""
    youtube_api_key: str = ""

    # ---- Ollama ----
    ollama_base_url: str = "http://localhost:11434"
    ollama_default_model: str = "qwen3"
    ollama_timeout_s: int = 300

    # ---- Whisper ----
    whisper_provider: Literal["groq", "local"] = "groq"
    whisper_model: str = "small"
    whisper_device: str = "auto"
    whisper_compute_type: str = "int8"

    # ---- TTS / Voice Studio / Voice Cloning (Voicebox & ElevenLabs) ----
    tts_default_engine: str = "edge_tts"
    elevenlabs_api_key: str = ""
    voicebox_base_url: str = ""
    voicebox_api_key: str = ""
    voicebox_binary: str = ""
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
    settings = Settings()
    _load_ai_settings_overrides(settings)
    return settings


def reload_settings() -> Settings:
    """Clear the LRU cache and return a freshly loaded Settings instance.
    
    Use this before any AI generation call so that keys saved via the
    settings UI (written to ai_settings.json) are always picked up.
    """
    get_settings.cache_clear()
    return get_settings()


def _load_ai_settings_overrides(settings: Settings) -> None:
    import json
    from pathlib import Path
    settings_file = Path(__file__).resolve().parent.parent.parent / "ai_settings.json"
    if settings_file.exists():
        try:
            data = json.loads(settings_file.read_text(encoding="utf-8"))
            if data.get("llm_provider_type"):
                settings.llm_provider_type = data["llm_provider_type"]
            if data.get("llm_base_url"):
                settings.llm_base_url = data["llm_base_url"]
            if data.get("llm_model"):
                settings.llm_model = data["llm_model"]
            if data.get("whisper_provider"):
                settings.whisper_provider = data["whisper_provider"]
            if data.get("voicebox_base_url"):
                settings.voicebox_base_url = data["voicebox_base_url"]
            if data.get("llm_api_key"):
                settings.llm_api_key = data["llm_api_key"]
                if settings.llm_provider_type in ("grok", "xai"):
                    settings.grok_api_key = data["llm_api_key"]
                elif settings.llm_provider_type == "groq":
                    settings.groq_api_key = data["llm_api_key"]
                elif settings.llm_provider_type == "openai":
                    settings.openai_api_key = data["llm_api_key"]
                elif settings.llm_provider_type == "anthropic":
                    settings.anthropic_api_key = data["llm_api_key"]
        except Exception:
            pass


def persist_ai_settings_overrides(
    provider_type: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
    whisper_provider: str | None = None,
    voicebox_base_url: str | None = None,
) -> Settings:
    import json
    from pathlib import Path
    settings = get_settings()
    settings_file = Path(__file__).resolve().parent.parent.parent / "ai_settings.json"

    data = {}
    if settings_file.exists():
        try:
            data = json.loads(settings_file.read_text(encoding="utf-8"))
        except Exception:
            data = {}

    if provider_type is not None:
        settings.llm_provider_type = provider_type
        data["llm_provider_type"] = provider_type
    if base_url is not None:
        settings.llm_base_url = base_url
        data["llm_base_url"] = base_url
    if model is not None:
        settings.llm_model = model
        data["llm_model"] = model
    if whisper_provider is not None:
        settings.whisper_provider = whisper_provider
        data["whisper_provider"] = whisper_provider
    if voicebox_base_url is not None:
        settings.voicebox_base_url = voicebox_base_url
        data["voicebox_base_url"] = voicebox_base_url

    if api_key is not None and api_key.strip():
        clean_key = api_key.strip()
        settings.llm_api_key = clean_key
        data["llm_api_key"] = clean_key
        curr_provider = provider_type or settings.llm_provider_type
        if curr_provider in ("grok", "xai"):
            settings.grok_api_key = clean_key
        elif curr_provider == "groq":
            settings.groq_api_key = clean_key
        elif curr_provider == "openai":
            settings.openai_api_key = clean_key
        elif curr_provider == "anthropic":
            settings.anthropic_api_key = clean_key

    try:
        settings_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except Exception:
        pass

    return settings