"""Unit tests for activity recognition."""
from __future__ import annotations

from app.ai.media_intelligence.activity_recognition import ActivityRecognitionEngine
from app.ai.media_intelligence.schemas import ScenePlan


def test_activity_recognition_detects_training():
    scenes = [
        ScenePlan(
            rank=1,
            start_seconds=0.0,
            end_seconds=60.0,
            duration_seconds=60.0,
            visual_description="Skills training workshop for community members.",
        )
    ]
    activities = ActivityRecognitionEngine().classify(
        scenes,
        filename="community_training.mp4",
        ocr_entries=[],
        transcript_excerpt="Training session on entrepreneurship.",
    )
    assert any(item.activity_type == "training" for item in activities)
