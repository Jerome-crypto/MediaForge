"""FastAPI application factory."""
from __future__ import annotations

import time
from collections import defaultdict
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_client import make_asgi_app

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.storage.minio import ensure_buckets
import app.workers.broker  # noqa: F401 — register Dramatiq broker and actors

log = get_logger("mediaforge.app")

# ── In-memory rate limiter store (per-IP, per auth path) ─────────────────────
# Maps ip -> list[request_timestamps]. Capped at a rolling 60-second window.
_rate_limit_store: dict[str, list[float]] = defaultdict(list)
_RATE_LIMIT_MAX = 30        # max requests
_RATE_LIMIT_WINDOW = 60     # per 60 seconds
_RATE_LIMITED_PREFIXES = ("/api/v1/auth/login", "/api/v1/auth/register", "/api/v1/auth/forgot-password")


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    settings = get_settings()
    log.info("app.startup", env=settings.app_env, version=settings.app_version)
    try:
        ensure_buckets()
        log.info("storage.buckets_ready")
    except Exception:
        log.warning("storage.buckets_init_failed", exc_info=True)
    # Report available background music tracks — missing files show as absent
    try:
        from app.ai.video_edit.music_mixer import MusicMixer, MOOD_TRACKS
        available = MusicMixer.available_moods()
        missing = sorted(set(MOOD_TRACKS) - set(available))
        log.info("music_mixer.startup_check", available=available, missing=missing)
        if missing:
            log.warning("music_mixer.tracks_missing", moods=missing)
    except Exception:
        pass  # non-fatal — Video Studio still works without music
    yield
    log.info("app.shutdown")


def create_app() -> FastAPI:
    settings = get_settings()
    is_production = settings.app_env == "production"

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        # Hide API docs in production — they expose your full schema to attackers
        docs_url=None if is_production else "/docs",
        redoc_url=None if is_production else "/redoc",
        openapi_url=None if is_production else "/openapi.json",
        lifespan=lifespan,
    )

    # ── Security response headers ─────────────────────────────────────────────
    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        if is_production:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response

    # ── Auth-route rate limiter ────────────────────────────────────────────────
    # Sliding-window counter per IP address on sensitive auth endpoints.
    @app.middleware("http")
    async def auth_rate_limiter(request: Request, call_next):
        path = request.url.path
        if any(path.startswith(prefix) for prefix in _RATE_LIMITED_PREFIXES):
            ip = request.client.host if request.client else "unknown"
            now = time.time()
            window_start = now - _RATE_LIMIT_WINDOW
            # Evict timestamps outside the current window
            _rate_limit_store[ip] = [
                ts for ts in _rate_limit_store[ip] if ts > window_start
            ]
            if len(_rate_limit_store[ip]) >= _RATE_LIMIT_MAX:
                log.warning("rate_limit.exceeded", ip=ip, path=path)
                return JSONResponse(
                    status_code=429,
                    content={"detail": {"code": "rate_limited", "message": "Too many requests. Please slow down."}},
                    headers={"Retry-After": str(_RATE_LIMIT_WINDOW)},
                )
            _rate_limit_store[ip].append(now)
        return await call_next(request)

    # ── CORS (outermost middleware) ──────────────────────────────────────────
    cors_origins = settings.cors_origins
    allow_all = "*" in cors_origins or cors_origins == ["*"]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if allow_all else cors_origins,
        allow_credentials=not allow_all,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Accept", "X-Requested-With", "Range"],
        expose_headers=["X-Request-ID", "Content-Range", "Accept-Ranges"],
        max_age=600,
    )

    register_exception_handlers(app)
    app.include_router(api_router)

    @app.get("/health", tags=["health"])
    async def health() -> dict[str, str]:
        return {
            "status": "ok",
            "app": settings.app_name,
            "version": settings.app_version,
        }

    metrics_app = make_asgi_app()
    app.mount("/metrics", metrics_app)

    return app


app = create_app()
