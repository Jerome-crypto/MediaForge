"""Sample background job for Sprint 1 queue infrastructure."""
from __future__ import annotations

import dramatiq

from app.core.logging import configure_logging, get_logger

log = get_logger("mediaforge.workers.sample")


@dramatiq.actor(max_retries=3, min_backoff=1000, max_backoff=10000)
def ping(message: str = "pong") -> str:
    """No-op job that logs a message — validates Redis + Dramatiq wiring."""
    configure_logging()
    log.info("worker.ping", message=message)
    return message
