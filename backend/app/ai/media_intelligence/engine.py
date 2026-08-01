"""Media intelligence analysis orchestrator."""
from __future__ import annotations

import tempfile
import uuid
from pathlib import Path

from app.ai.media_intelligence.activity_recognition import ActivityRecognitionEngine
from app.ai.media_intelligence.highlight_detection import HighlightDetectionEngine
from app.ai.media_intelligence.ocr import OCREngine
from app.ai.media_intelligence.scene_analysis import SceneDetectionEngine
from app.ai.media_intelligence.schemas import MediaAnalysisResult, ScenePlan
from app.ai.media_intelligence.search import MediaSearchEngine
from app.ai.media_intelligence.speaker_analysis import SpeakerAnalysisEngine
from app.ai.media_intelligence.timeline import TimelineBuilder
from app.ai.media_intelligence.visual_analysis import VisualAnalysisEngine
from app.models.asset import AssetType


class MediaIntelligenceEngine:
    def __init__(self) -> None:
        self._scenes = SceneDetectionEngine()
        self._visual = VisualAnalysisEngine()
        self._ocr = OCREngine()
        self._speakers = SpeakerAnalysisEngine()
        self._activities = ActivityRecognitionEngine()
        self._highlights = HighlightDetectionEngine()
        self._timeline = TimelineBuilder()
        self._search = MediaSearchEngine()

    def analyze(
        self,
        *,
        media_bytes: bytes,
        filename: str,
        file_type: str,
        project_id: uuid.UUID,
        media_record_id: uuid.UUID,
        transcript_text: str | None = None,
    ) -> MediaAnalysisResult:
        is_image = file_type == AssetType.IMAGE.value
        is_video = file_type == AssetType.VIDEO.value

        suffix = Path(filename).suffix or (".jpg" if is_image else ".mp4")
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(media_bytes)
            media_path = Path(tmp.name)

        try:
            duration = 0.0 if is_image else (self._scenes.probe_duration(media_path) or 60.0)
            scenes = self._build_scenes(media_path, is_image=is_image, duration=duration)
            shots = [] if is_image else self._scenes.detect_shots(media_path, scenes, duration_seconds=duration)

            frames = self._visual.extract_key_frames(
                media_path,
                scenes,
                project_id=project_id,
                media_record_id=media_record_id,
                is_image=is_image,
            )

            if is_image:
                ocr_entries = self._ocr.extract_from_image(media_path)
            else:
                ocr_entries = self._ocr.extract_from_video(media_path, scenes)

            enriched_scenes: list[ScenePlan] = []
            all_entities = []
            for scene in scenes:
                face_count = self._visual.detect_faces(media_path, scene, is_image=is_image)
                scene_ocr = self._ocr_text_for_scene(ocr_entries, scene)
                visual_description = self._visual.describe_scene(
                    filename=filename,
                    scene=scene,
                    ocr_text=scene_ocr,
                    face_count=face_count,
                    transcript_excerpt=transcript_text,
                )
                emotion_label, emotion_confidence = self._visual.estimate_emotion(
                    face_count=face_count,
                    visual_description=visual_description,
                )
                entities = self._visual.detect_entities(
                    filename=filename,
                    visual_description=visual_description,
                    ocr_text=scene_ocr,
                    timestamp_seconds=(scene.start_seconds + scene.end_seconds) / 2,
                )
                all_entities.extend(entities)
                enriched_scenes.append(
                    ScenePlan(
                        rank=scene.rank,
                        start_seconds=scene.start_seconds,
                        end_seconds=scene.end_seconds,
                        duration_seconds=scene.duration_seconds,
                        description=scene.description,
                        visual_description=visual_description,
                        face_count=face_count,
                        emotion_label=emotion_label,
                        emotion_confidence=emotion_confidence,
                    )
                )

            speakers = self._speakers.detect_speakers(transcript_text, duration_seconds=duration or None)
            activities = self._activities.classify(
                enriched_scenes,
                filename=filename,
                ocr_entries=ocr_entries,
                transcript_excerpt=transcript_text,
            )
            highlights = self._highlights.detect(
                scenes=enriched_scenes,
                shots=shots,
                activities=activities,
                speakers=speakers,
                ocr_entries=ocr_entries,
                transcript_excerpt=transcript_text,
            )

            result = MediaAnalysisResult(
                duration_seconds=duration if not is_image else 0.0,
                scenes=enriched_scenes,
                shots=shots,
                frames=frames,
                entities=all_entities,
                activities=activities,
                highlights=highlights,
                ocr_entries=ocr_entries,
                speakers=speakers,
            )
            result.timeline = self._timeline.build(result, transcript_excerpt=transcript_text)
            return result
        finally:
            media_path.unlink(missing_ok=True)

    def search(
        self,
        query: str,
        result: MediaAnalysisResult,
        *,
        transcript_text: str | None = None,
        knowledge_summary: str | None = None,
    ):
        return self._search.search(
            query,
            result,
            transcript_excerpt=transcript_text,
            knowledge_summary=knowledge_summary,
        )

    def _build_scenes(self, media_path: Path, *, is_image: bool, duration: float) -> list[ScenePlan]:
        if is_image:
            return [
                ScenePlan(
                    rank=1,
                    start_seconds=0.0,
                    end_seconds=0.0,
                    duration_seconds=0.0,
                    description="Image content",
                )
            ]
        return self._scenes.detect_scenes(media_path, duration_seconds=duration)

    @staticmethod
    def _ocr_text_for_scene(ocr_entries, scene: ScenePlan) -> str | None:
        texts = [
            entry.detected_text
            for entry in ocr_entries
            if entry.timestamp_seconds is not None
            and scene.start_seconds <= entry.timestamp_seconds <= scene.end_seconds
        ]
        if not texts and ocr_entries and scene.start_seconds == 0 and scene.end_seconds == 0:
            return ocr_entries[0].detected_text
        return " ".join(texts) if texts else None
