"""Unit tests for visual analysis fallbacks."""
from __future__ import annotations

from unittest.mock import MagicMock

from app.ai.media_intelligence.schemas import ScenePlan
from app.ai.media_intelligence.visual_analysis import VisualAnalysisEngine


def test_describe_scene_fallback():
    mock_llm = MagicMock()
    mock_llm.generate_sync.side_effect = RuntimeError("offline")
    scene = ScenePlan(rank=1, start_seconds=0.0, end_seconds=10.0, duration_seconds=10.0)
    text = VisualAnalysisEngine(llm=mock_llm).describe_scene(
        filename="training.jpg",
        scene=scene,
        ocr_text="Welcome",
        face_count=3,
        transcript_excerpt=None,
    )
    assert "training.jpg" in text
    assert "Welcome" in text

