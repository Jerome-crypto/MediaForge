"""Key frame extraction, face detection, and visual descriptions."""
from __future__ import annotations

import json
import uuid
from pathlib import Path

from app.ai.media_intelligence.schemas import EntityPlan, FramePlan, ScenePlan
from app.ai.prompts.loader import render_prompt
from app.ai.providers.ollama import OllamaProvider
from app.storage.minio import MEDIA_FRAMES_BUCKET, put_object

FACE_CASCADE = "haarcascade_frontalface_default.xml"


class VisualAnalysisEngine:
    def __init__(self, llm: OllamaProvider | None = None) -> None:
        self._llm = llm or OllamaProvider()

    def extract_key_frames(
        self,
        media_path: Path,
        scenes: list[ScenePlan],
        *,
        project_id: uuid.UUID,
        media_record_id: uuid.UUID,
        is_image: bool = False,
    ) -> list[FramePlan]:
        if is_image:
            return self._extract_image_frame(media_path, project_id, media_record_id, scenes)

        frames: list[FramePlan] = []
        try:
            import cv2
        except ImportError:
            return self._placeholder_frames(scenes, project_id, media_record_id)

        cap = cv2.VideoCapture(str(media_path))
        if not cap.isOpened():
            return self._placeholder_frames(scenes, project_id, media_record_id)

        for scene in scenes:
            midpoint = (scene.start_seconds + scene.end_seconds) / 2
            cap.set(cv2.CAP_PROP_POS_MSEC, midpoint * 1000)
            ret, frame = cap.read()
            if not ret:
                continue
            height, width = frame.shape[:2]
            ok, encoded = cv2.imencode(".jpg", frame)
            if not ok:
                continue
            key = f"{project_id}/{media_record_id}/frame_{scene.rank}.jpg"
            put_object(MEDIA_FRAMES_BUCKET, key, encoded.tobytes(), "image/jpeg")
            frames.append(
                FramePlan(
                    timestamp_seconds=midpoint,
                    storage_path=key,
                    scene_rank=scene.rank,
                    width=width,
                    height=height,
                    metadata={"scene_rank": scene.rank},
                )
            )
        cap.release()
        if not frames:
            return self._placeholder_frames(scenes, project_id, media_record_id)
        return frames

    def detect_faces(self, media_path: Path, scene: ScenePlan, *, is_image: bool = False) -> int:
        try:
            import cv2
        except ImportError:
            return 0

        cascade_path = Path(cv2.data.haarcascades) / FACE_CASCADE
        face_cascade = cv2.CascadeClassifier(str(cascade_path))
        if face_cascade.empty():
            return 0

        if is_image:
            image = cv2.imread(str(media_path))
            if image is None:
                return 0
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, 1.1, 4)
            return len(faces)

        cap = cv2.VideoCapture(str(media_path))
        if not cap.isOpened():
            return 0
        midpoint = (scene.start_seconds + scene.end_seconds) / 2
        cap.set(cv2.CAP_PROP_POS_MSEC, midpoint * 1000)
        ret, frame = cap.read()
        cap.release()
        if not ret:
            return 0
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.1, 4)
        return len(faces)

    def describe_scene(
        self,
        *,
        filename: str,
        scene: ScenePlan,
        ocr_text: str | None,
        face_count: int | None,
        transcript_excerpt: str | None,
    ) -> str:
        prompt = render_prompt(
            "media_intelligence",
            filename=filename,
            scene_start=str(scene.start_seconds),
            scene_end=str(scene.end_seconds),
            ocr_text=ocr_text or "",
            face_count=str(face_count or 0),
            transcript_excerpt=(transcript_excerpt or "")[:500],
        )
        try:
            return self._llm.generate_sync(prompt).strip()
        except Exception:
            parts = [f"Visual segment from {filename}"]
            if ocr_text:
                parts.append(f"on-screen text: {ocr_text[:120]}")
            if face_count:
                parts.append(f"{face_count} people visible")
            return ". ".join(parts) + "."

    def detect_entities(
        self,
        *,
        filename: str,
        visual_description: str,
        ocr_text: str | None,
        timestamp_seconds: float | None,
    ) -> list[EntityPlan]:
        haystack = f"{filename} {visual_description} {ocr_text or ''}".lower()
        catalog = [
            ("tool", "equipment"),
            ("vehicle", "vehicle"),
            ("building", "building"),
            ("product", "product"),
            ("animal", "animal"),
            ("person", "community member"),
        ]
        entities: list[EntityPlan] = []
        for entity_type, label in catalog:
            if label.split()[0] in haystack or entity_type in haystack:
                entities.append(
                    EntityPlan(
                        entity_type=entity_type,
                        label=label,
                        timestamp_seconds=timestamp_seconds,
                        confidence=0.6,
                    )
                )
        return entities[:6]

    def estimate_emotion(self, *, face_count: int | None, visual_description: str) -> tuple[str | None, float | None]:
        text = visual_description.lower()
        if any(word in text for word in ("celebration", "smile", "applause", "joy")):
            return "celebration", 0.7
        if any(word in text for word in ("training", "workshop", "learning", "engaged")):
            return "engagement", 0.65
        if any(word in text for word in ("concern", "challenge", "difficult")):
            return "concern", 0.6
        if face_count and face_count >= 3:
            return "positive", 0.55
        return "neutral", 0.5

    def _extract_image_frame(
        self,
        media_path: Path,
        project_id: uuid.UUID,
        media_record_id: uuid.UUID,
        scenes: list[ScenePlan],
    ) -> list[FramePlan]:
        body = media_path.read_bytes()
        key = f"{project_id}/{media_record_id}/frame_1.jpg"
        put_object(MEDIA_FRAMES_BUCKET, key, body, "image/jpeg")
        width = height = None
        try:
            import cv2
            import numpy as np

            arr = np.frombuffer(body, dtype=np.uint8)
            image = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            if image is not None:
                height, width = image.shape[:2]
        except Exception:
            pass
        scene_rank = scenes[0].rank if scenes else 1
        return [
            FramePlan(
                timestamp_seconds=0.0,
                storage_path=key,
                scene_rank=scene_rank,
                width=width,
                height=height,
                metadata={"source": "image"},
            )
        ]

    @staticmethod
    def _placeholder_frames(
        scenes: list[ScenePlan],
        project_id: uuid.UUID,
        media_record_id: uuid.UUID,
    ) -> list[FramePlan]:
        placeholder = json.dumps({"placeholder": True}).encode("utf-8")
        frames: list[FramePlan] = []
        for scene in scenes:
            key = f"{project_id}/{media_record_id}/frame_{scene.rank}.json"
            put_object(MEDIA_FRAMES_BUCKET, key, placeholder, "application/json")
            midpoint = (scene.start_seconds + scene.end_seconds) / 2
            frames.append(
                FramePlan(
                    timestamp_seconds=midpoint,
                    storage_path=key,
                    scene_rank=scene.rank,
                    metadata={"placeholder": True},
                )
            )
        return frames
