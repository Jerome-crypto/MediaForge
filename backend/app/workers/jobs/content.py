"""Content studio background jobs."""
from __future__ import annotations

import dramatiq

from app.services.content_runner import ContentRunner

_runner = ContentRunner()


def enqueue_batch_generation(
    knowledge_record_id: str,
    content_types: list[str],
    tone: str,
    content_ids: list[str],
) -> None:
    batch_generation_job.send(knowledge_record_id, content_types, tone, content_ids)


@dramatiq.actor(max_retries=3, min_backoff=2000, max_backoff=30000)
def facebook_generation_job(content_id: str) -> None:
    _runner.run_single_generation(content_id, job_type="facebook_generation_job")


@dramatiq.actor(max_retries=3, min_backoff=2000, max_backoff=30000)
def linkedin_generation_job(content_id: str) -> None:
    _runner.run_single_generation(content_id, job_type="linkedin_generation_job")


@dramatiq.actor(max_retries=3, min_backoff=2000, max_backoff=30000)
def blog_generation_job(content_id: str) -> None:
    _runner.run_single_generation(content_id, job_type="blog_generation_job")


@dramatiq.actor(max_retries=3, min_backoff=2000, max_backoff=30000)
def impact_story_job(content_id: str) -> None:
    _runner.run_single_generation(content_id, job_type="impact_story_job")


@dramatiq.actor(max_retries=3, min_backoff=2000, max_backoff=30000)
def donor_update_job(content_id: str) -> None:
    _runner.run_single_generation(content_id, job_type="donor_update_job")


@dramatiq.actor(max_retries=3, min_backoff=2000, max_backoff=30000)
def batch_generation_job(
    knowledge_record_id: str,
    content_types: list[str],
    tone: str,
    content_ids: list[str],
) -> None:
    _runner.run_batch_generation(knowledge_record_id, content_types, tone, content_ids)
