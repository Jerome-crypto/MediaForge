"""Dramatiq broker configuration."""
from __future__ import annotations

import dramatiq
from dramatiq.brokers.redis import RedisBroker

from app.core.config import get_settings

settings = get_settings()
_redis_url = settings.redis_url
if "protocol=" not in _redis_url:
    _sep = "&" if "?" in _redis_url else "?"
    _redis_url = f"{_redis_url}{_sep}protocol=2"

broker = RedisBroker(url=_redis_url)
dramatiq.set_broker(broker)

# Import job modules so actors register with the broker.
from app.workers.jobs import content, knowledge, media_intelligence, pipeline, podcast, sample, story, video, voice  # noqa: E402, F401
