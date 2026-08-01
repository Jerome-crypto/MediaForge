"""Unit tests for video project runner."""
from __future__ import annotations

import json
import uuid
from unittest.mock import MagicMock, patch

from app.ai.video_studio.schemas import VideoGenerationResult, VideoScoreResult
from app.services.video_runner import VideoProjectRunner


@patch("app.services.video_runner.StoryVideoEngine")
@patch("app.services.video_runner.sync_session_scope")
def test_video_runner_completes_generation(mock_scope, mock_engine_cls):
    session = MagicMock()
    mock_scope.return_value.__enter__.return_value = session

    record = MagicMock()
    record.id = uuid.uuid4()
    record.project_id = uuid.uuid4()
    record.story_id = uuid.uuid4()
    record.narration_id = None
    record.template_type = "ngo_impact_story"
    record.aspect_ratios_json = json.dumps(["16_9"])
    record.resolution = "1080p"
    record.brand_json = None
    record.jobs = []

    story = MagicMock()
    result = VideoGenerationResult(
        video_plan={"scene_count": 1},
        scenes=[],
        subtitles=[],
        renders=[],
        score=VideoScoreResult(8, 8, 8, 8, 8, 8),
    )
    mock_engine_cls.return_value.generate_video.return_value = result

    video_repo = MagicMock()
    video_repo.get_by_id_sync.return_value = record
    story_repo = MagicMock()
    story_repo.get_by_id_sync.return_value = story
    narration_repo = MagicMock()

    with patch("app.services.video_runner.VideoProjectRepository", return_value=video_repo), patch(
        "app.services.video_runner.StoryRepository", return_value=story_repo
    ), patch("app.services.video_runner.NarrationRepository", return_value=narration_repo):
        VideoProjectRunner().run_generation(str(record.id))

    video_repo.mark_processing_sync.assert_called_once()
    video_repo.save_generation_sync.assert_called_once_with(record, result)
