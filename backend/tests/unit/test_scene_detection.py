"""Unit tests for scene detection."""
from __future__ import annotations

from app.ai.media_intelligence.scene_analysis import SceneDetectionEngine


def test_scene_detection_splits_long_duration():
    scenes = SceneDetectionEngine().detect_scenes(
        __import__("pathlib").Path("unused.mp4"),
        duration_seconds=95.0,
    )
    assert len(scenes) >= 3
    assert scenes[0].start_seconds == 0.0
    assert scenes[-1].end_seconds == 95.0


def test_scene_detection_single_short_clip():
    scenes = SceneDetectionEngine().detect_scenes(
        __import__("pathlib").Path("unused.mp4"),
        duration_seconds=12.0,
    )
    assert len(scenes) == 1
    assert scenes[0].duration_seconds == 12.0
