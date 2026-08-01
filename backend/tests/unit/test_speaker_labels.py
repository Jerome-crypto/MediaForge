"""Unit tests for speaker label parsing."""
from __future__ import annotations

from app.ai.media_intelligence.speaker_analysis import SpeakerAnalysisEngine


def test_speaker_analysis_parses_labels():
    text = "Jane: Hello everyone.\nJohn: Thank you for joining."
    speakers = SpeakerAnalysisEngine().detect_speakers(text, duration_seconds=120.0)
    assert len(speakers) >= 2
