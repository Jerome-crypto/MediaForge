"""Typed application settings.

Pydantic-settings reads from the environment (and an optional `.env` file in
the backend root). Every MediaForge-specific variable is namespaced
`MEDIAFORGE_*`; legacy `PARKA_*` keys are intentionally not honoured.
"""
from __future__ import annotations

import os
import glob
import shutil
from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


def ensure_ffmpeg_in_path() -> None:
    """Ensure ffmpeg and ffprobe are on PATH (e.g. Gyan.FFmpeg from winget)."""
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        user_home = os.path.expanduser("~")
        candidates = glob.glob(
            os.path.join(user_home, "AppData", "Local", "Microsoft", "WinGet", "Packages", "**", "ffmpeg.exe"),
            recursive=True,
        )
        if candidates:
            bin_dir = os.path.dirname(candidates[0])
            os.environ["PATH"] = bin_dir + os.pathsep + os.environ.get("PATH", "")


ensure_ffmpeg_in_path()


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

    @field_validator("database_url", mode="before")
    @classmethod
    def _ensure_asyncpg_scheme(cls, v: object) -> object:
        if isinstance(v, str) and v.startswith("postgresql://"):
            return v.replace("postgresql://", "postgresql+asyncpg://", 1)
        return v

    # ---- Redis / Dramatiq ----
    redis_url: str = "redis://localhost:6379/0"
    worker_sync_fallback: bool = True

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

    # ---- TTS / Voice Studio / Voice Cloning (Chatterbox, Voicebox & ElevenLabs) ----
    tts_default_engine: str = "edge_tts"
    elevenlabs_api_key: str = ""
    # Chatterbox — MIT-licensed open-source zero-shot voice cloning (recommended)
    chatterbox_base_url: str = ""   # e.g. http://chatterbox:8004
    chatterbox_api_key: str = ""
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

    @model_validator(mode="before")
    @classmethod
    def _resolve_mediaforge_env_aliases(cls, data: object) -> object:
        if not isinstance(data, dict):
            return data

        # Map MEDIAFORGE_* env vars to settings fields if not already populated
        alias_map = {
            "database_url": ["MEDIAFORGE_DATABASE_URL", "DATABASE_URL"],
            "database_url_sync": ["MEDIAFORGE_DATABASE_URL_SYNC", "DATABASE_URL_SYNC"],
            "redis_url": ["MEDIAFORGE_REDIS_URL", "REDIS_URL"],
            "minio_endpoint": ["MEDIAFORGE_MINIO_ENDPOINT", "MINIO_ENDPOINT"],
            "minio_public_endpoint": ["MEDIAFORGE_MINIO_PUBLIC_ENDPOINT", "MINIO_PUBLIC_ENDPOINT"],
            "minio_access_key": ["MEDIAFORGE_MINIO_ACCESS_KEY", "MINIO_ACCESS_KEY", "MINIO_ROOT_USER"],
            "minio_secret_key": ["MEDIAFORGE_MINIO_SECRET_KEY", "MINIO_SECRET_KEY", "MINIO_ROOT_PASSWORD"],
            "minio_region": ["MEDIAFORGE_MINIO_REGION", "MINIO_REGION"],
            "jwt_secret": ["MEDIAFORGE_JWT_SECRET", "JWT_SECRET"],
            "jwt_refresh_secret": ["MEDIAFORGE_JWT_REFRESH_SECRET", "JWT_REFRESH_SECRET"],
            "cors_origins": ["MEDIAFORGE_CORS_ORIGINS", "CORS_ORIGINS"],
            "llm_provider_type": ["MEDIAFORGE_LLM_PROVIDER_TYPE", "LLM_PROVIDER_TYPE"],
            "llm_api_key": ["MEDIAFORGE_LLM_API_KEY", "LLM_API_KEY"],
            "llm_base_url": ["MEDIAFORGE_LLM_BASE_URL", "LLM_BASE_URL"],
            "llm_model": ["MEDIAFORGE_LLM_MODEL", "LLM_MODEL"],
            "groq_api_key": ["MEDIAFORGE_GROQ_API_KEY", "GROQ_API_KEY"],
            "grok_api_key": ["MEDIAFORGE_GROK_API_KEY", "GROK_API_KEY"],
            "openai_api_key": ["MEDIAFORGE_OPENAI_API_KEY", "OPENAI_API_KEY"],
            "anthropic_api_key": ["MEDIAFORGE_ANTHROPIC_API_KEY", "ANTHROPIC_API_KEY"],
            "whisper_provider": ["MEDIAFORGE_WHISPER_PROVIDER", "WHISPER_PROVIDER"],
            "voicebox_base_url": ["MEDIAFORGE_VOICEBOX_BASE_URL", "VOICEBOX_BASE_URL"],
            "voicebox_api_key": ["MEDIAFORGE_VOICEBOX_API_KEY", "VOICEBOX_API_KEY"],
            "voicebox_binary": ["MEDIAFORGE_VOICEBOX_BINARY", "VOICEBOX_BINARY"],
            "chatterbox_base_url": ["MEDIAFORGE_CHATTERBOX_BASE_URL", "CHATTERBOX_BASE_URL"],
            "chatterbox_api_key": ["MEDIAFORGE_CHATTERBOX_API_KEY", "CHATTERBOX_API_KEY"],
            "kokoro_base_url": ["MEDIAFORGE_KOKORO_BASE_URL", "KOKORO_BASE_URL"],
            "kokoro_binary": ["MEDIAFORGE_KOKORO_BINARY", "KOKORO_BINARY"],
            "piper_binary": ["MEDIAFORGE_PIPER_BINARY", "PIPER_BINARY"],
            "piper_voices_dir": ["MEDIAFORGE_PIPER_VOICES_DIR", "PIPER_VOICES_DIR"],
            "elevenlabs_api_key": ["MEDIAFORGE_ELEVENLABS_API_KEY", "ELEVENLABS_API_KEY"],
        }

        for field, env_vars in alias_map.items():
            if not data.get(field):
                for ev in env_vars:
                    val = os.environ.get(ev) or os.environ.get(ev.lower())
                    if val:
                        data[field] = val
                        break

        # Cross-wire LLM key if provider is groq/openai/etc.
        curr_provider = data.get("llm_provider_type") or os.environ.get("MEDIAFORGE_LLM_PROVIDER_TYPE") or os.environ.get("LLM_PROVIDER_TYPE") or "groq"
        if not data.get("llm_api_key"):
            if curr_provider == "groq" and data.get("groq_api_key"):
                data["llm_api_key"] = data["groq_api_key"]
            elif curr_provider == "openai" and data.get("openai_api_key"):
                data["llm_api_key"] = data["openai_api_key"]
            elif curr_provider in ("grok", "xai") and data.get("grok_api_key"):
                data["llm_api_key"] = data["grok_api_key"]
            elif curr_provider == "anthropic" and data.get("anthropic_api_key"):
                data["llm_api_key"] = data["anthropic_api_key"]
        elif data.get("llm_api_key"):
            if curr_provider == "groq" and not data.get("groq_api_key"):
                data["groq_api_key"] = data["llm_api_key"]
            elif curr_provider == "openai" and not data.get("openai_api_key"):
                data["openai_api_key"] = data["llm_api_key"]
            elif curr_provider in ("grok", "xai") and not data.get("grok_api_key"):
                data["grok_api_key"] = data["llm_api_key"]

        return data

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
    if hasattr(get_settings, "cache_clear"):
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