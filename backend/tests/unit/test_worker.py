"""Unit tests for sample worker job."""
from __future__ import annotations

from app.workers.jobs.sample import ping


def test_ping_returns_message() -> None:
    assert ping("hello") == "hello"
