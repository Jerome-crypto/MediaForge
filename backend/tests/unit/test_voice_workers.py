"""Unit tests for voice worker enqueue helpers."""
from __future__ import annotations

from unittest.mock import patch

from app.workers.jobs.voice import (
    enqueue_narration_generation,
    enqueue_voice_preview,
    narration_generation_job,
    podcast_narration_job,
    story_narration_job,
    voice_preview_job,
)


@patch.object(narration_generation_job, "send")
def test_enqueue_narration_generation(mock_send):
    enqueue_narration_generation("narration-id", ["wav", "mp3"])
    mock_send.assert_called_once_with("narration-id", ["wav", "mp3"])


@patch.object(voice_preview_job, "send")
def test_enqueue_voice_preview(mock_send):
    enqueue_voice_preview("voice-id")
    mock_send.assert_called_once_with("voice-id")


@patch("app.workers.jobs.voice._runner")
def test_named_narration_jobs_delegate(mock_runner):
    podcast_narration_job("id", ["wav"])
    story_narration_job("id", ["mp3"])
    narration_generation_job("id", ["wav"])
    assert mock_runner.run_generation.call_count == 3


@patch("app.workers.jobs.voice._runner")
def test_voice_preview_job_actor(mock_runner):
    voice_preview_job("voice-id")
    mock_runner.run_voice_preview.assert_called_once_with("voice-id")
