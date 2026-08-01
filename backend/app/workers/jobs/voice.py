"""Voice studio background jobs."""
from __future__ import annotations

import dramatiq

from app.services.narration_runner import NarrationRunner

_runner = NarrationRunner()


def enqueue_narration_generation(
    narration_id: str, output_formats: list[str] | None = None
) -> None:
    narration_generation_job.send(narration_id, output_formats)


def enqueue_voice_preview(voice_id: str) -> None:
    voice_preview_job.send(voice_id)


@dramatiq.actor(max_retries=3, min_backoff=2000, max_backoff=30000)
def narration_generation_job(narration_id: str, output_formats: list[str] | None = None) -> None:
    _runner.run_generation(narration_id, output_formats=output_formats)


@dramatiq.actor(actor_name="voice_preview_job", max_retries=3, min_backoff=2000, max_backoff=30000)
def voice_preview_job(voice_id: str) -> None:
    _runner.run_voice_preview(voice_id)


@dramatiq.actor(actor_name="podcast_narration_job", max_retries=3, min_backoff=2000, max_backoff=30000)
def podcast_narration_job(narration_id: str, output_formats: list[str] | None = None) -> None:
    _runner.run_generation(narration_id, output_formats=output_formats)


@dramatiq.actor(actor_name="story_narration_job", max_retries=3, min_backoff=2000, max_backoff=30000)
def story_narration_job(narration_id: str, output_formats: list[str] | None = None) -> None:
    _runner.run_generation(narration_id, output_formats=output_formats)
