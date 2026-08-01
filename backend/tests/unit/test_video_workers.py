"""Unit tests for video worker enqueue helpers."""
from __future__ import annotations

from unittest.mock import patch

from app.workers.jobs.video import (
    enqueue_story_video_generation,
    preview_render_job,
    story_video_generation_job,
    video_render_job,
)


@patch.object(story_video_generation_job, "send")
def test_enqueue_story_video_generation(mock_send):
    enqueue_story_video_generation("video-id")
    mock_send.assert_called_once_with("video-id")


@patch("app.workers.jobs.video._runner")
def test_named_video_jobs_delegate(mock_runner):
    video_render_job("id")
    preview_render_job("id")
    assert mock_runner.run_generation.call_count == 2
