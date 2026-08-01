"""Unit tests for media intelligence runner."""
from __future__ import annotations

import uuid
from unittest.mock import MagicMock, patch

from app.ai.media_intelligence.schemas import ActivityPlan, MediaAnalysisResult, ScenePlan
from app.services.media_intelligence_runner import MediaIntelligenceRunner


@patch("app.services.media_intelligence_runner.put_object")
@patch("app.services.media_intelligence_runner.get_object", return_value=b"video-bytes")
@patch("app.services.media_intelligence_runner.MediaIntelligenceEngine")
@patch("app.services.media_intelligence_runner.sync_session_scope")
def test_media_intelligence_runner(mock_scope, mock_engine_cls, _mock_get, _mock_put):
    session = MagicMock()
    mock_scope.return_value.__enter__.return_value = session

    asset = MagicMock()
    asset.id = uuid.uuid4()
    asset.project_id = uuid.uuid4()
    asset.file_type = "video"
    asset.storage_path = "p/event.mp4"
    asset.original_filename = "event.mp4"
    session.get.return_value = asset

    record = MagicMock()
    record.id = uuid.uuid4()
    analysis = MediaAnalysisResult(
        duration_seconds=120.0,
        scenes=[
            ScenePlan(rank=1, start_seconds=0.0, end_seconds=60.0, duration_seconds=60.0, description="Scene")
        ],
        activities=[
            ActivityPlan(activity_type="training", start_seconds=0.0, end_seconds=120.0, confidence=0.8)
        ],
    )
    mock_engine_cls.return_value.analyze.return_value = analysis

    media_repo = MagicMock()
    media_repo.get_by_asset_sync.return_value = None
    media_repo.create_pending_sync.return_value = record
    transcript_repo = MagicMock()
    transcript_repo.get_by_asset_sync.return_value = None

    with patch(
        "app.services.media_intelligence_runner.MediaIntelligenceRepository",
        return_value=media_repo,
    ), patch(
        "app.services.media_intelligence_runner.TranscriptRepository",
        return_value=transcript_repo,
    ):
        MediaIntelligenceRunner().run_analysis(str(asset.id))

    media_repo.mark_processing_sync.assert_called_once()
    media_repo.save_analysis_sync.assert_called_once_with(record, analysis)
