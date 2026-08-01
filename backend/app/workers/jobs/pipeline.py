"""Content intelligence background jobs."""
from __future__ import annotations

import dramatiq

from app.services.pipeline_runner import PipelineRunner

_runner = PipelineRunner()


@dramatiq.actor(max_retries=3, min_backoff=2000, max_backoff=30000)
def audio_extraction_job(asset_id: str) -> None:
    _runner.run_audio_extraction(asset_id)


@dramatiq.actor(max_retries=3, min_backoff=2000, max_backoff=30000)
def transcription_job(transcript_id: str) -> None:
    _runner.run_transcription(transcript_id)


@dramatiq.actor(max_retries=3, min_backoff=2000, max_backoff=30000)
def intelligence_generation_job(transcript_id: str) -> None:
    _runner.run_intelligence_generation(transcript_id)
