"""Token blacklist backed by Redis.

On logout (or forced invalidation), we store the token JTI (JWT ID)
in Redis with a TTL matching the token's remaining lifetime.
``is_blacklisted`` is called in ``get_current_user`` to reject stolen tokens.
"""
from __future__ import annotations

from datetime import datetime, timezone

import redis as _redis

from app.core.config import get_settings

_client: _redis.Redis | None = None

_BLACKLIST_PREFIX = "jti:blacklist:"


def _get_client() -> _redis.Redis:
    global _client
    if _client is None:
        settings = get_settings()
        _client = _redis.from_url(settings.redis_url, decode_responses=True)
    return _client


def blacklist_token(jti: str, exp: int) -> None:
    """Store a JTI in the blacklist until the token's natural expiry."""
    now = int(datetime.now(timezone.utc).timestamp())
    ttl = max(exp - now, 1)
    try:
        _get_client().setex(f"{_BLACKLIST_PREFIX}{jti}", ttl, "1")
    except Exception:
        # Redis unavailable — fail open (log but don't crash)
        pass


def is_blacklisted(jti: str) -> bool:
    """Return True if this JTI has been revoked."""
    try:
        return _get_client().exists(f"{_BLACKLIST_PREFIX}{jti}") == 1
    except Exception:
        return False
