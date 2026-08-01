"""Unit tests for visual entity detection."""
from __future__ import annotations

from app.ai.media_intelligence.visual_analysis import VisualAnalysisEngine


def test_detect_entities_from_description():
    entities = VisualAnalysisEngine().detect_entities(
        filename="community_vehicle_event.mp4",
        visual_description="Community members near a building with equipment.",
        ocr_text=None,
        timestamp_seconds=10.0,
    )
    labels = {entity.label for entity in entities}
    assert "building" in labels or "equipment" in labels
