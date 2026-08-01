"""Unit tests for speaker analysis."""
from __future__ import annotations

from app.ai.media_intelligence.speaker_analysis import SpeakerAnalysisEngine


def test_speaker_analysis_splits_paragraphs():
    text = "Paragraph one.\n\nParagraph two.\n\nParagraph three."
    speakers = SpeakerAnalysisEngine().detect_speakers(text, duration_seconds=90.0)
    assert len(speakers) == 3
    assert speakers[0].speaker_label == "Speaker A"


def test_speaker_analysis_single_speaker():
    speakers = SpeakerAnalysisEngine().detect_speakers("One block of speech.", duration_seconds=60.0)
    assert len(speakers) == 1
    assert speakers[0].speaker_label == "Speaker A"
