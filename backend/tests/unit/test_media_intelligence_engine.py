"""Unit tests for media intelligence engine."""
from __future__ import annotations

import uuid
from unittest.mock import MagicMock, patch

from app.ai.media_intelligence.engine import MediaIntelligenceEngine
from app.models.asset import AssetType


@patch("app.ai.media_intelligence.visual_analysis.get_llm_provider")
@patch("app.ai.media_intelligence.visual_analysis.put_object")
def test_media_intelligence_engine_analyzes_image(_mock_put, mock_get_llm):
    mock_llm = MagicMock()
    mock_llm.generate_sync.return_value = "Training workshop scene."
    mock_get_llm.return_value = mock_llm
    # Minimal JPEG header bytes are enough for image path analysis.
    jpeg = (
        b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
        b"\xff\xd9"
    )
    result = MediaIntelligenceEngine().analyze(
        media_bytes=jpeg,
        filename="community_training.jpg",
        file_type=AssetType.IMAGE.value,
        project_id=uuid.uuid4(),
        media_record_id=uuid.uuid4(),
        transcript_text="Community training program with measurable impact.",
    )
    assert len(result.scenes) == 1
    assert result.timeline
    assert result.activities
    assert result.highlights
