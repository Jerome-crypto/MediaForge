"""Unit tests for highlight detection."""
from __future__ import annotations

from app.ai.media_intelligence.highlight_detection import HighlightDetectionEngine
from app.ai.media_intelligence.schemas import ScenePlan


def test_highlight_detection_finds_engaged_scene():
    scenes = [
        ScenePlan(
            rank=1,
            start_seconds=0.0,
            end_seconds=30.0,
            duration_seconds=30.0,
            description="Workshop",
            visual_description="Community training workshop with engaged participants.",
            face_count=8,
            emotion_label="engagement",
            emotion_confidence=0.8,
        )
    ]
    highlights = HighlightDetectionEngine().detect(
        scenes=scenes,
        shots=[],
        activities=[],
        speakers=[],
        ocr_entries=[],
        transcript_excerpt="This impact success was important for the community.",
    )
    assert highlights
    assert highlights[0].confidence >= 0.45
