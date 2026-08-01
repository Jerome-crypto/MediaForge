"""Dramatiq broker configuration."""
from __future__ import annotations

import dramatiq
from dramatiq.brokers.redis import RedisBroker

from app.core.config import get_settings

settings = get_settings()
broker = RedisBroker(url=settings.redis_url)
dramatiq.set_broker(broker)

# Import job modules so actors register with the broker.
from app.workers.jobs import content, knowledge, media_intelligence, pipeline, podcast, sample, story, video, voice  # noqa: E402, F401
