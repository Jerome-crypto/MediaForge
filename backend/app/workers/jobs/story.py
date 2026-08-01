"""Storytelling background jobs."""
from __future__ import annotations

import dramatiq

from app.services.story_runner import StoryRunner

_runner = StoryRunner()


def enqueue_story_batch(
    knowledge_record_id: str,
    _story_types: list[str],
    _audience: str,
    supplemental_text: str | None,
    framework_type: str | None,
    story_ids: list[str],
) -> None:
    story_generation_batch_job.send(knowledge_record_id, story_ids, supplemental_text, framework_type)


@dramatiq.actor(max_retries=3, min_backoff=2000, max_backoff=30000)
def story_generation_job(story_id: str, supplemental_text: str | None = None, framework_type: str | None = None) -> None:
    _runner.run_story_generation(story_id, supplemental_text=supplemental_text, framework_type=framework_type)


@dramatiq.actor(actor_name="story_success_job", max_retries=3, min_backoff=2000, max_backoff=30000)
def success_story_job(story_id: str, supplemental_text: str | None = None, framework_type: str | None = None) -> None:
    _runner.run_story_generation(story_id, supplemental_text=supplemental_text, framework_type=framework_type)


@dramatiq.actor(actor_name="story_impact_story_job", max_retries=3, min_backoff=2000, max_backoff=30000)
def impact_story_job(story_id: str, supplemental_text: str | None = None, framework_type: str | None = None) -> None:
    _runner.run_story_generation(story_id, supplemental_text=supplemental_text, framework_type=framework_type)


@dramatiq.actor(actor_name="story_case_study_job", max_retries=3, min_backoff=2000, max_backoff=30000)
def case_study_job(story_id: str, supplemental_text: str | None = None, framework_type: str | None = None) -> None:
    _runner.run_story_generation(story_id, supplemental_text=supplemental_text, framework_type=framework_type)


@dramatiq.actor(actor_name="story_testimonial_job", max_retries=3, min_backoff=2000, max_backoff=30000)
def testimonial_job(story_id: str, supplemental_text: str | None = None, framework_type: str | None = None) -> None:
    _runner.run_story_generation(story_id, supplemental_text=supplemental_text, framework_type=framework_type)


@dramatiq.actor(actor_name="story_analysis_job_actor", max_retries=3, min_backoff=2000, max_backoff=30000)
def story_analysis_job(story_id: str, supplemental_text: str | None = None, framework_type: str | None = None) -> None:
    _runner.run_story_generation(story_id, supplemental_text=supplemental_text, framework_type=framework_type)


@dramatiq.actor(max_retries=3, min_backoff=2000, max_backoff=30000)
def story_generation_batch_job(
    knowledge_record_id: str,
    story_ids: list[str],
    supplemental_text: str | None = None,
    framework_type: str | None = None,
) -> None:
    _runner.run_batch_generation(
        knowledge_record_id,
        story_ids,
        supplemental_text=supplemental_text,
        framework_type=framework_type,
    )
