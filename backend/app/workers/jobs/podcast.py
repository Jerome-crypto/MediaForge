"""Podcast background jobs."""
from __future__ import annotations

import dramatiq

from app.services.podcast_runner import PodcastRunner

_runner = PodcastRunner()


def enqueue_podcast_generation(podcast_id: str, supplemental_text: str | None = None) -> None:
    podcast_generation_job.send(podcast_id, supplemental_text)


@dramatiq.actor(max_retries=3, min_backoff=2000, max_backoff=30000)
def podcast_generation_job(podcast_id: str, supplemental_text: str | None = None) -> None:
    _runner.run_generation(podcast_id, supplemental_text=supplemental_text)


@dramatiq.actor(actor_name="podcast_script_job", max_retries=3, min_backoff=2000, max_backoff=30000)
def podcast_script_job(podcast_id: str, supplemental_text: str | None = None) -> None:
    _runner.run_generation(podcast_id, supplemental_text=supplemental_text)


@dramatiq.actor(actor_name="podcast_show_notes_job", max_retries=3, min_backoff=2000, max_backoff=30000)
def show_notes_job(podcast_id: str, supplemental_text: str | None = None) -> None:
    _runner.run_generation(podcast_id, supplemental_text=supplemental_text)


@dramatiq.actor(actor_name="podcast_chapter_generation_job", max_retries=3, min_backoff=2000, max_backoff=30000)
def chapter_generation_job(podcast_id: str, supplemental_text: str | None = None) -> None:
    _runner.run_generation(podcast_id, supplemental_text=supplemental_text)


@dramatiq.actor(actor_name="podcast_title_generation_job", max_retries=3, min_backoff=2000, max_backoff=30000)
def title_generation_job(podcast_id: str, supplemental_text: str | None = None) -> None:
    _runner.run_generation(podcast_id, supplemental_text=supplemental_text)


@dramatiq.actor(actor_name="podcast_quality_analysis_job", max_retries=3, min_backoff=2000, max_backoff=30000)
def quality_analysis_job(podcast_id: str, supplemental_text: str | None = None) -> None:
    _runner.run_generation(podcast_id, supplemental_text=supplemental_text)
