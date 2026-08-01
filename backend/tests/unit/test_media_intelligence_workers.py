"""Unit tests for media intelligence workers."""
from __future__ import annotations

from unittest.mock import patch

from app.workers.jobs.media_intelligence import (
    enqueue_media_intelligence,
    highlight_detection_job,
    media_indexing_job,
)


@patch.object(media_indexing_job, "send")
def test_enqueue_media_intelligence(mock_send):
    enqueue_media_intelligence("asset-id")
    mock_send.assert_called_once_with("asset-id")


@patch("app.workers.jobs.media_intelligence._runner")
def test_named_media_jobs_delegate(mock_runner):
    highlight_detection_job("asset-id")
    mock_runner.run_analysis.assert_called_once_with("asset-id")
