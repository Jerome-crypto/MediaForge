"""Unit tests for shot detection heuristics."""
from __future__ import annotations

from app.ai.media_intelligence.scene_analysis import SceneDetectionEngine
from app.ai.media_intelligence.schemas import ScenePlan


def test_shot_detection_builds_segments():
    scenes = [
        ScenePlan(rank=1, start_seconds=0.0, end_seconds=12.0, duration_seconds=12.0),
        ScenePlan(rank=2, start_seconds=12.0, end_seconds=24.0, duration_seconds=12.0),
    ]
    shots = SceneDetectionEngine().detect_shots(
        __import__("pathlib").Path("unused.mp4"),
        scenes,
        duration_seconds=24.0,
    )
    assert len(shots) >= 2
    assert shots[0].transition_type == "cut"
