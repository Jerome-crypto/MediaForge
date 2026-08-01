"""Unit tests for story video engine."""
from __future__ import annotations

import uuid
from unittest.mock import patch

import pytest

from app.ai.video_studio.engine import StoryVideoEngine
from app.core.errors import ValidationError
from app.models.knowledge import KnowledgeRecord
from app.models.story import Story


def _story() -> Story:
    return Story(
        project_id=uuid.uuid4(),
        knowledge_record_id=uuid.uuid4(),
        story_type="impact_story",
        audience="donors",
        framework_type="challenge_action_impact",
        status="completed",
        progress_percent=100,
        arc_beginning="Beginning",
        arc_challenge="Challenge",
        arc_action="Action",
        arc_result="Result",
    )


@patch("app.ai.video_studio.rendering.service.put_object")
@patch("app.ai.video_studio.rendering.service.signed_url", return_value="https://minio.test/video")
def test_story_video_engine_generates_plan(_mock_url, _mock_put):
    result = StoryVideoEngine().generate_video(
        project_id=uuid.uuid4(),
        video_project_id=uuid.uuid4(),
        story=_story(),
        assets=[],
        template_type="ngo_impact_story",
        aspect_ratios=["16_9"],
        resolution="1080p",
    )
    assert result.video_plan["scene_count"] >= 4
    assert len(result.scenes) >= 4
    assert len(result.subtitles) == 2
    assert len(result.renders) >= 2
    assert result.score is not None


def test_story_video_engine_rejects_invalid_template():
    with patch("app.ai.video_studio.rendering.service.put_object"):
        with pytest.raises(ValidationError):
            StoryVideoEngine().generate_video(
                project_id=uuid.uuid4(),
                video_project_id=uuid.uuid4(),
                story=_story(),
                assets=[],
                template_type="invalid",
                aspect_ratios=["16_9"],
                resolution="1080p",
            )
