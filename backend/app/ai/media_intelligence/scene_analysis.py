"""Scene and shot boundary detection."""
from __future__ import annotations

import subprocess
from pathlib import Path

from app.ai.media_intelligence.schemas import ScenePlan, ShotPlan

DEFAULT_SCENE_SECONDS = 30.0
SHOT_MIN_SECONDS = 2.0


class SceneDetectionEngine:
    def detect_scenes(self, media_path: Path, *, duration_seconds: float | None = None) -> list[ScenePlan]:
        duration = duration_seconds or self.probe_duration(media_path) or 60.0
        if duration <= DEFAULT_SCENE_SECONDS:
            return [
                ScenePlan(
                    rank=1,
                    start_seconds=0.0,
                    end_seconds=duration,
                    duration_seconds=duration,
                    description="Full media segment",
                )
            ]

        scenes: list[ScenePlan] = []
        start = 0.0
        rank = 1
        while start < duration:
            end = min(start + DEFAULT_SCENE_SECONDS, duration)
            scenes.append(
                ScenePlan(
                    rank=rank,
                    start_seconds=start,
                    end_seconds=end,
                    duration_seconds=end - start,
                    description=f"Scene {rank}",
                )
            )
            start = end
            rank += 1
        return scenes

    def detect_shots(
        self,
        media_path: Path,
        scenes: list[ScenePlan],
        *,
        duration_seconds: float | None = None,
    ) -> list[ShotPlan]:
        duration = duration_seconds or self.probe_duration(media_path) or (
            scenes[-1].end_seconds if scenes else 60.0
        )
        opencv_shots = self._detect_shots_opencv(media_path, duration)
        if opencv_shots:
            return opencv_shots

        shots: list[ShotPlan] = []
        rank = 1
        for scene in scenes:
            cursor = scene.start_seconds
            while cursor < scene.end_seconds:
                end = min(cursor + SHOT_MIN_SECONDS * 3, scene.end_seconds)
                shots.append(
                    ShotPlan(
                        rank=rank,
                        start_seconds=cursor,
                        end_seconds=end,
                        duration_seconds=end - cursor,
                        scene_rank=scene.rank,
                        transition_type="cut",
                        confidence=0.5,
                    )
                )
                cursor = end
                rank += 1
        return shots

    @staticmethod
    def probe_duration(media_path: Path) -> float | None:
        cmd = [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(media_path),
        ]
        try:
            result = subprocess.run(cmd, check=True, capture_output=True, text=True)
            return float(result.stdout.strip())
        except (FileNotFoundError, subprocess.CalledProcessError, ValueError):
            return None

    def _detect_shots_opencv(self, media_path: Path, duration: float) -> list[ShotPlan]:
        try:
            import cv2
            import numpy as np
        except ImportError:
            return []

        cap = cv2.VideoCapture(str(media_path))
        if not cap.isOpened():
            return []

        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        prev_hist = None
        boundaries = [0.0]
        frame_idx = 0
        sample_every = max(int(fps // 2), 1)

        while True:
            ret, frame = cap.read()
            if not ret:
                break
            if frame_idx % sample_every != 0:
                frame_idx += 1
                continue
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            hist = cv2.calcHist([gray], [0], None, [64], [0, 256])
            hist = cv2.normalize(hist, hist).flatten()
            if prev_hist is not None:
                diff = float(np.linalg.norm(hist - prev_hist))
                if diff > 0.35:
                    boundaries.append(frame_idx / fps)
            prev_hist = hist
            frame_idx += 1
        cap.release()

        boundaries.append(duration)
        unique = sorted({round(b, 2) for b in boundaries})
        shots: list[ShotPlan] = []
        for rank, (start, end) in enumerate(zip(unique, unique[1:]), start=1):
            if end <= start:
                continue
            shots.append(
                ShotPlan(
                    rank=rank,
                    start_seconds=start,
                    end_seconds=end,
                    duration_seconds=end - start,
                    transition_type="cut",
                    confidence=0.75,
                )
            )
        return shots
