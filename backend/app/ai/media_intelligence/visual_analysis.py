"""Key frame extraction, face detection, and visual descriptions."""
from __future__ import annotations

import json
import uuid
from pathlib import Path

from app.ai.media_intelligence.schemas import EntityPlan, FramePlan, ScenePlan
from app.ai.prompts.loader import render_prompt
from app.ai.providers import LLMProvider, get_llm_provider
from app.storage.minio import MEDIA_FRAMES_BUCKET, put_object

FACE_CASCADE = "haarcascade_frontalface_default.xml"


class VisualAnalysisEngine:
    def __init__(self, llm: LLMProvider | None = None) -> None:
        self._llm = llm or get_llm_provider()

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
                    image_bytes=encoded.tobytes(),
                )
            )
        cap.release()
        if not frames:
            return self._placeholder_frames(scenes, project_id, media_record_id)
        return frames

    def detect_faces(self, media_path: Path, scene: ScenePlan, *, is_image: bool = False) -> int:
        try:
            import cv2
            if not hasattr(cv2, "data") or not hasattr(cv2.data, "haarcascades"):
                return 0
            cascade_path = Path(cv2.data.haarcascades) / FACE_CASCADE
            if not cascade_path.exists():
                return 0
            face_cascade = cv2.CascadeClassifier(str(cascade_path))
            if face_cascade.empty():
                return 0
        except Exception:
            return 0

        try:
            if is_image:
                image = cv2.imread(str(media_path))
                if image is None:
                    return 0
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
                faces = face_cascade.detectMultiScale(gray, 1.1, 4)
                return len(faces)
        except Exception:
            return 0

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
        frame_bytes: bytes | None = None,
        ocr_text: str | None = None,
        face_count: int | None = None,
        transcript_excerpt: str | None = None,
    ) -> str:
        # 1. Try real vision inspection via Groq Vision API or Ollama Vision
        if frame_bytes:
            vision_desc = self._describe_with_vision_api(frame_bytes)
            if vision_desc:
                return vision_desc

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

    def _describe_with_vision_api(self, frame_bytes: bytes) -> str | None:
        import base64
        import httpx
        from app.core.config import get_settings

        settings = get_settings()
        b64_img = base64.b64encode(frame_bytes).decode("utf-8")

        # 1. Free Cloud Open-Source Vision (Groq: llama-3.2-11b-vision-preview)
        api_key = settings.groq_api_key or settings.llm_api_key
        if api_key:
            try:
                url = "https://api.groq.com/openai/v1/chat/completions"
                headers = {
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                }
                payload = {
                    "model": "llama-3.2-11b-vision-preview",
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "text",
                                    "text": (
                                        "Describe what is happening in this video scene in 1-2 concise, factual sentences. "
                                        "Focus on people, activity, setting, and mood."
                                    ),
                                },
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:image/jpeg;base64,{b64_img}"
                                    },
                                },
                            ],
                        }
                    ],
                    "temperature": 0.2,
                    "max_tokens": 120,
                }
                with httpx.Client(timeout=10.0) as client:
                    resp = client.post(url, headers=headers, json=payload)
                    if resp.status_code == 200:
                        data = resp.json()
                        desc = data.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
                        if desc:
                            return desc
            except Exception:
                pass

        # 2. Free Local Vision (Ollama: moondream, llava, or qwen2.5-vl)
        try:
            ollama_url = f"{settings.ollama_base_url.rstrip('/')}/api/generate"
            payload = {
                "model": "moondream",
                "prompt": "Describe what is happening in this video frame in 1-2 concise sentences.",
                "images": [b64_img],
                "stream": False,
            }
            with httpx.Client(timeout=15.0) as client:
                resp = client.post(ollama_url, json=payload)
                if resp.status_code == 200:
                    data = resp.json()
                    desc = data.get("response", "").strip()
                    if desc:
                        return desc
        except Exception:
            pass

        return None


    def detect_entities(
        self,
        *,
        filename: str,
        visual_description: str,
        ocr_text: str | None,
        timestamp_seconds: float | None,
    ) -> list[EntityPlan]:
        """Use LLM to extract entities from the visual description; fall back to heuristics."""
        prompt = (
            "You are a structured extraction assistant. "
            "Given the visual description of a video frame, identify all notable entities (people, tools, vehicles, products, animals, buildings, etc.). "
            "Return a JSON object with key \"entities\", an array where each item has: entity_type (string), label (string), confidence (0.0–1.0). "
            f"Filename: {filename}\n"
            f"OCR text on screen: {ocr_text or 'none'}\n"
            f"Visual description: {visual_description}\n"
            "JSON:"
        )
        try:
            raw = self._llm.generate_sync(prompt, json_mode=True)
            data = __import__("json").loads(raw)
            entities = [
                EntityPlan(
                    entity_type=e.get("entity_type", "other"),
                    label=e.get("label", "unknown"),
                    timestamp_seconds=timestamp_seconds,
                    confidence=float(e.get("confidence", 0.6)),
                )
                for e in data.get("entities", [])
                if e.get("label")
            ]
            return entities[:8]
        except Exception:
            # Graceful fallback: simple keyword detection
            haystack = f"{filename} {visual_description} {ocr_text or ''}".lower()
            catalog = [
                ("tool", "equipment"),
                ("vehicle", "vehicle"),
                ("building", "building"),
                ("product", "product"),
                ("animal", "animal"),
                ("person", "community member"),
            ]
            entities = []
            for entity_type, label in catalog:
                if entity_type in haystack:
                    entities.append(
                        EntityPlan(
                            entity_type=entity_type,
                            label=label,
                            timestamp_seconds=timestamp_seconds,
                            confidence=0.5,
                        )
                    )
            return entities[:6]

    def estimate_emotion(
        self, *, face_count: int | None, visual_description: str
    ) -> tuple[str | None, float | None]:
        """Use LLM to estimate the dominant emotion/mood from the scene description."""
        prompt = (
            "Classify the dominant emotion or mood of this visual scene in one word "
            "(e.g. celebration, engagement, concern, neutral, excitement, sadness). "
            "Return a JSON object with keys \"emotion\" (string) and \"confidence\" (0.0–1.0).\n"
            f"Faces visible: {face_count or 0}\n"
            f"Scene description: {visual_description}\n"
            "JSON:"
        )
        try:
            raw = self._llm.generate_sync(prompt, json_mode=True)
            data = __import__("json").loads(raw)
            emotion = data.get("emotion", "neutral")
            confidence = float(data.get("confidence", 0.6))
            return emotion, confidence
        except Exception:
            # Graceful fallback: keyword heuristics
            text = visual_description.lower()
            if any(w in text for w in ("celebration", "smile", "applause", "joy")):
                return "celebration", 0.65
            if any(w in text for w in ("training", "workshop", "learning", "engaged")):
                return "engagement", 0.6
            if any(w in text for w in ("concern", "challenge", "difficult")):
                return "concern", 0.55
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
                image_bytes=body,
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
