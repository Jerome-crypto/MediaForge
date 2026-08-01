"""Unit tests for emotion estimation."""
from __future__ import annotations

from app.ai.media_intelligence.visual_analysis import VisualAnalysisEngine


def test_estimate_emotion_celebration():
    label, confidence = VisualAnalysisEngine().estimate_emotion(
        face_count=5,
        visual_description="A celebration with smiles and applause.",
    )
    assert label == "celebration"
    assert confidence is not None
