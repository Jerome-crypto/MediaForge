"""Story video background jobs."""
from __future__ import annotations

import dramatiq

from app.services.video_runner import VideoProjectRunner

_runner = VideoProjectRunner()


def enqueue_story_video_generation(video_project_id: str) -> None:
    story_video_generation_job.send(video_project_id)


@dramatiq.actor(max_retries=3, min_backoff=2000, max_backoff=30000)
def story_video_generation_job(video_project_id: str) -> None:
    _runner.run_generation(video_project_id)


@dramatiq.actor(actor_name="scene_generation_job", max_retries=3, min_backoff=2000, max_backoff=30000)
def scene_generation_job(video_project_id: str) -> None:
    _runner.run_generation(video_project_id)


@dramatiq.actor(actor_name="asset_matching_job", max_retries=3, min_backoff=2000, max_backoff=30000)
def asset_matching_job(video_project_id: str) -> None:
    _runner.run_generation(video_project_id)


@dramatiq.actor(actor_name="subtitle_generation_job", max_retries=3, min_backoff=2000, max_backoff=30000)
def subtitle_generation_job(video_project_id: str) -> None:
    _runner.run_generation(video_project_id)


@dramatiq.actor(actor_name="video_render_job", max_retries=3, min_backoff=2000, max_backoff=30000)
def video_render_job(video_project_id: str) -> None:
    _runner.run_generation(video_project_id)


@dramatiq.actor(actor_name="preview_render_job", max_retries=3, min_backoff=2000, max_backoff=30000)
def preview_render_job(video_project_id: str) -> None:
    _runner.run_generation(video_project_id)


def enqueue_ai_video_edit(job_id: str) -> None:
    video_ai_edit_job.send(job_id)


@dramatiq.actor(actor_name="video_ai_edit_job", max_retries=2, min_backoff=2000, max_backoff=30000)
def video_ai_edit_job(job_id: str) -> None:
    from app.services.video_edit_service import run_edit_job_sync
    run_edit_job_sync(job_id)
