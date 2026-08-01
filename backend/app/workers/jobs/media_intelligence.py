"""Media intelligence background jobs."""
from __future__ import annotations

import dramatiq

from app.services.media_intelligence_runner import MediaIntelligenceRunner

_runner = MediaIntelligenceRunner()


def enqueue_media_intelligence(asset_id: str) -> None:
    media_indexing_job.send(asset_id)


@dramatiq.actor(max_retries=3, min_backoff=2000, max_backoff=30000)
def media_indexing_job(asset_id: str) -> None:
    _runner.run_analysis(asset_id)


@dramatiq.actor(actor_name="scene_detection_job", max_retries=3, min_backoff=2000, max_backoff=30000)
def scene_detection_job(asset_id: str) -> None:
    _runner.run_analysis(asset_id)


@dramatiq.actor(actor_name="ocr_job", max_retries=3, min_backoff=2000, max_backoff=30000)
def ocr_job(asset_id: str) -> None:
    _runner.run_analysis(asset_id)


@dramatiq.actor(actor_name="frame_extraction_job", max_retries=3, min_backoff=2000, max_backoff=30000)
def frame_extraction_job(asset_id: str) -> None:
    _runner.run_analysis(asset_id)


@dramatiq.actor(actor_name="activity_detection_job", max_retries=3, min_backoff=2000, max_backoff=30000)
def activity_detection_job(asset_id: str) -> None:
    _runner.run_analysis(asset_id)


@dramatiq.actor(actor_name="highlight_detection_job", max_retries=3, min_backoff=2000, max_backoff=30000)
def highlight_detection_job(asset_id: str) -> None:
    _runner.run_analysis(asset_id)
