"""Unit tests for ClipGeneratorService highlight extraction and timestamp shifting."""
from __future__ import annotations

import pytest

from app.services.clip_generator import ClipGeneratorService


def test_find_clip_candidates_short_video():
    service = ClipGeneratorService()
    candidates = service.find_clip_candidates(
        whisper_segments=[],
        total_duration=35.0,
        max_clips=3,
        min_duration_s=20.0,
        max_duration_s=55.0,
    )
    assert len(candidates) == 1
    assert candidates[0].start_seconds == 0.0
    assert candidates[0].end_seconds == 35.0


def test_find_clip_candidates_with_transcript():
    service = ClipGeneratorService()
    segments = [
        {"start": 0.0, "end": 6.0, "text": "Why do most community projects fail in the first year?"},
        {"start": 6.0, "end": 14.0, "text": "The key secret is that people forget to listen to local leaders."},
        {"start": 14.0, "end": 22.0, "text": "When we changed our approach, the impact was immediate and powerful."},
        {"start": 22.0, "end": 32.0, "text": "We saw communities transform their own local economies completely."},
        {"start": 32.0, "end": 42.0, "text": "Now, let's talk about the logistics and daily routines."},
        {"start": 42.0, "end": 50.0, "text": "Here is what our teams do every morning on site."},
        {"start": 50.0, "end": 60.0, "text": "They meet with local councils and inspect the irrigation networks."},
        {"start": 60.0, "end": 75.0, "text": "The results have created a new model for rural development."},
    ]

    candidates = service.find_clip_candidates(
        whisper_segments=segments,
        total_duration=75.0,
        max_clips=2,
        min_duration_s=20.0,
        max_duration_s=40.0,
    )

    assert len(candidates) >= 1
    # First candidate should start at a compelling hook
    top = candidates[0]
    assert top.start_seconds < 35.0
    assert top.end_seconds > top.start_seconds + 15.0
    assert len(top.title) > 0


def test_shift_whisper_segments():
    service = ClipGeneratorService()
    raw_segments = [
        {
            "start": 10.0,
            "end": 15.0,
            "text": "Hello world",
            "words": [
                {"word": "Hello", "start": 10.0, "end": 12.0},
                {"word": "world", "start": 12.5, "end": 15.0},
            ],
        },
        {
            "start": 16.0,
            "end": 20.0,
            "text": "This is great",
            "words": [
                {"word": "This", "start": 16.0, "end": 17.0},
                {"word": "is", "start": 17.1, "end": 18.0},
                {"word": "great", "start": 18.1, "end": 20.0},
            ],
        },
        {
            "start": 25.0,
            "end": 30.0,
            "text": "Too far away",
            "words": [{"word": "Too", "start": 25.0, "end": 26.0}],
        },
    ]

    # Target window is [10.0, 22.0]
    shifted = service._shift_whisper_segments(raw_segments, start_s=10.0, end_s=22.0)

    assert len(shifted) == 2
    # First segment start should be 0.0 (10.0 - 10.0)
    assert shifted[0]["start"] == 0.0
    assert shifted[0]["end"] == 5.0
    assert shifted[0]["words"][0]["word"] == "Hello"
    assert shifted[0]["words"][0]["start"] == 0.0
    assert shifted[0]["words"][0]["end"] == 2.0

    # Second segment start should be 6.0 (16.0 - 10.0)
    assert shifted[1]["start"] == 6.0
    assert shifted[1]["end"] == 10.0
    assert shifted[1]["words"][0]["start"] == 6.0
