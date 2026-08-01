"""Media intelligence application service."""
from __future__ import annotations

import uuid

from app.ai.media_intelligence.engine import MediaIntelligenceEngine
from app.ai.media_intelligence.schemas import MediaAnalysisResult
from app.core.errors import NotFoundError, ValidationError
from app.models.asset import AssetType
from app.models.media_intelligence import MediaIntelligenceRecord
from app.repositories.asset import AssetRepository
from app.repositories.knowledge import KnowledgeRepository
from app.repositories.media_intelligence import MediaIntelligenceRepository
from app.repositories.transcript import TranscriptRepository
from app.schemas.media_intelligence import (
    MediaActivityResponse,
    MediaEntityResponse,
    MediaFrameResponse,
    MediaHighlightListResponse,
    MediaHighlightResponse,
    MediaIntelligenceJobResponse,
    MediaIntelligenceRecordResponse,
    MediaOCRListResponse,
    MediaOCRResponse,
    MediaSceneListResponse,
    MediaSceneResponse,
    MediaSearchHitResponse,
    MediaSearchResponse,
    MediaShotResponse,
    MediaSpeakerResponse,
    MediaTimelineEntryResponse,
    MediaTimelineResponse,
)
from app.storage.minio import MEDIA_FRAMES_BUCKET, signed_url


class MediaIntelligenceService:
    def __init__(
        self,
        media_repo: MediaIntelligenceRepository,
        asset_repo: AssetRepository,
        transcript_repo: TranscriptRepository,
        knowledge_repo: KnowledgeRepository,
        engine: MediaIntelligenceEngine | None = None,
    ) -> None:
        self._media = media_repo
        self._assets = asset_repo
        self._transcripts = transcript_repo
        self._knowledge = knowledge_repo
        self._engine = engine or MediaIntelligenceEngine()

    async def _require_record(self, owner_id: uuid.UUID, asset_id: uuid.UUID) -> MediaIntelligenceRecord:
        asset = await self._assets.get_by_id_for_owner(asset_id, owner_id)
        if asset is None:
            raise NotFoundError("asset not found")
        record = await self._media.get_by_asset_for_owner(asset_id, owner_id)
        if record is None:
            raise NotFoundError("media intelligence record not found")
        return record

    async def get_timeline(self, owner_id: uuid.UUID, asset_id: uuid.UUID) -> MediaTimelineResponse:
        record = await self._require_record(owner_id, asset_id)
        entries = record.__dict__.get("timeline_entries") or []
        return MediaTimelineResponse(
            asset_id=asset_id,
            duration_seconds=record.duration_seconds,
            entries=[
                MediaTimelineEntryResponse(
                    id=item.id,
                    timestamp_seconds=item.timestamp_seconds,
                    entry_type=item.entry_type,
                    title=item.title,
                    content=item.content,
                    rank=item.rank,
                )
                for item in sorted(entries, key=lambda e: (e.timestamp_seconds, e.rank))
            ],
        )

    async def get_scenes(self, owner_id: uuid.UUID, asset_id: uuid.UUID) -> MediaSceneListResponse:
        record = await self._require_record(owner_id, asset_id)
        scenes = record.__dict__.get("scenes") or []
        items = [
            MediaSceneResponse(
                id=scene.id,
                rank=scene.rank,
                start_seconds=scene.start_seconds,
                end_seconds=scene.end_seconds,
                duration_seconds=scene.duration_seconds,
                description=scene.description,
                visual_description=scene.visual_description,
                face_count=scene.face_count,
                emotion_label=scene.emotion_label,
                emotion_confidence=scene.emotion_confidence,
            )
            for scene in sorted(scenes, key=lambda s: s.rank)
        ]
        return MediaSceneListResponse(asset_id=asset_id, items=items, total=len(items))

    async def get_highlights(self, owner_id: uuid.UUID, asset_id: uuid.UUID) -> MediaHighlightListResponse:
        record = await self._require_record(owner_id, asset_id)
        highlights = record.__dict__.get("highlights") or []
        items = [
            MediaHighlightResponse(
                id=item.id,
                start_seconds=item.start_seconds,
                end_seconds=item.end_seconds,
                title=item.title,
                reason=item.reason,
                confidence=item.confidence,
            )
            for item in highlights
        ]
        return MediaHighlightListResponse(asset_id=asset_id, items=items, total=len(items))

    async def get_ocr(self, owner_id: uuid.UUID, asset_id: uuid.UUID) -> MediaOCRListResponse:
        record = await self._require_record(owner_id, asset_id)
        ocr_entries = record.__dict__.get("ocr_entries") or []
        items = [
            MediaOCRResponse(
                id=item.id,
                detected_text=item.detected_text,
                timestamp_seconds=item.timestamp_seconds,
                confidence=item.confidence,
            )
            for item in ocr_entries
        ]
        return MediaOCRListResponse(asset_id=asset_id, items=items, total=len(items))

    async def search(self, owner_id: uuid.UUID, asset_id: uuid.UUID, query: str) -> MediaSearchResponse:
        if not query.strip():
            raise ValidationError("search query is required")

        record = await self._require_record(owner_id, asset_id)
        transcript = await self._transcripts.get_by_asset_for_owner(asset_id, owner_id)
        knowledge = await self._knowledge.get_by_asset_for_owner(asset_id, owner_id)
        analysis = self._record_to_analysis(record)
        hits = self._engine.search(
            query,
            analysis,
            transcript_text=transcript.content if transcript else None,
            knowledge_summary=knowledge.short_summary if knowledge else None,
        )
        return MediaSearchResponse(
            asset_id=asset_id,
            query=query,
            hits=[
                MediaSearchHitResponse(
                    source=hit.source,
                    timestamp_seconds=hit.timestamp_seconds,
                    title=hit.title,
                    snippet=hit.snippet,
                    score=hit.score,
                )
                for hit in hits
            ],
            total=len(hits),
        )

    async def get_record(self, owner_id: uuid.UUID, asset_id: uuid.UUID) -> MediaIntelligenceRecordResponse:
        record = await self._require_record(owner_id, asset_id)
        return self._to_response(record)

    @classmethod
    def _to_response(cls, record: MediaIntelligenceRecord) -> MediaIntelligenceRecordResponse:
        scenes = record.__dict__.get("scenes") or []
        return MediaIntelligenceRecordResponse(
            id=record.id,
            asset_id=record.asset_id,
            project_id=record.project_id,
            duration_seconds=record.duration_seconds,
            status=record.status,
            progress_percent=record.progress_percent,
            generated_at=record.generated_at,
            scenes=[
                MediaSceneResponse(
                    id=scene.id,
                    rank=scene.rank,
                    start_seconds=scene.start_seconds,
                    end_seconds=scene.end_seconds,
                    duration_seconds=scene.duration_seconds,
                    description=scene.description,
                    visual_description=scene.visual_description,
                    face_count=scene.face_count,
                    emotion_label=scene.emotion_label,
                    emotion_confidence=scene.emotion_confidence,
                )
                for scene in sorted(scenes, key=lambda s: s.rank)
            ],
            shots=[
                MediaShotResponse(
                    id=item.id,
                    rank=item.rank,
                    start_seconds=item.start_seconds,
                    end_seconds=item.end_seconds,
                    duration_seconds=item.duration_seconds,
                    transition_type=item.transition_type,
                    confidence=item.confidence,
                )
                for item in (record.__dict__.get("shots") or [])
            ],
            frames=[
                MediaFrameResponse(
                    id=item.id,
                    timestamp_seconds=item.timestamp_seconds,
                    storage_path=item.storage_path,
                    preview_url=signed_url(MEDIA_FRAMES_BUCKET, item.storage_path),
                    width=item.width,
                    height=item.height,
                )
                for item in (record.__dict__.get("frames") or [])
            ],
            entities=[
                MediaEntityResponse(
                    id=item.id,
                    entity_type=item.entity_type,
                    label=item.label,
                    timestamp_seconds=item.timestamp_seconds,
                    confidence=item.confidence,
                )
                for item in (record.__dict__.get("entities") or [])
            ],
            activities=[
                MediaActivityResponse(
                    id=item.id,
                    activity_type=item.activity_type,
                    start_seconds=item.start_seconds,
                    end_seconds=item.end_seconds,
                    confidence=item.confidence,
                    description=item.description,
                )
                for item in (record.__dict__.get("activities") or [])
            ],
            highlights=[
                MediaHighlightResponse(
                    id=item.id,
                    start_seconds=item.start_seconds,
                    end_seconds=item.end_seconds,
                    title=item.title,
                    reason=item.reason,
                    confidence=item.confidence,
                )
                for item in (record.__dict__.get("highlights") or [])
            ],
            ocr_entries=[
                MediaOCRResponse(
                    id=item.id,
                    detected_text=item.detected_text,
                    timestamp_seconds=item.timestamp_seconds,
                    confidence=item.confidence,
                )
                for item in (record.__dict__.get("ocr_entries") or [])
            ],
            speakers=[
                MediaSpeakerResponse(
                    id=item.id,
                    speaker_label=item.speaker_label,
                    start_seconds=item.start_seconds,
                    end_seconds=item.end_seconds,
                    segment_count=item.segment_count,
                )
                for item in (record.__dict__.get("speakers") or [])
            ],
            timeline_entries=[
                MediaTimelineEntryResponse(
                    id=item.id,
                    timestamp_seconds=item.timestamp_seconds,
                    entry_type=item.entry_type,
                    title=item.title,
                    content=item.content,
                    rank=item.rank,
                )
                for item in sorted(
                    record.__dict__.get("timeline_entries") or [],
                    key=lambda e: (e.timestamp_seconds, e.rank),
                )
            ],
            jobs=[
                MediaIntelligenceJobResponse(
                    id=item.id,
                    job_type=item.job_type,
                    status=item.status,
                    progress_percent=item.progress_percent,
                    error_message=item.error_message,
                )
                for item in (record.__dict__.get("jobs") or [])
            ],
        )

    @staticmethod
    def _record_to_analysis(record: MediaIntelligenceRecord) -> MediaAnalysisResult:
        from app.ai.media_intelligence.schemas import (
            ActivityPlan,
            EntityPlan,
            FramePlan,
            HighlightPlan,
            OCRPlan,
            ScenePlan,
            ShotPlan,
            SpeakerPlan,
            TimelineEntryPlan,
        )

        scenes = record.__dict__.get("scenes") or []
        return MediaAnalysisResult(
            duration_seconds=record.duration_seconds,
            scenes=[
                ScenePlan(
                    rank=scene.rank,
                    start_seconds=scene.start_seconds,
                    end_seconds=scene.end_seconds,
                    duration_seconds=scene.duration_seconds,
                    description=scene.description,
                    visual_description=scene.visual_description,
                    face_count=scene.face_count,
                    emotion_label=scene.emotion_label,
                    emotion_confidence=scene.emotion_confidence,
                )
                for scene in scenes
            ],
            shots=[
                ShotPlan(
                    rank=item.rank,
                    start_seconds=item.start_seconds,
                    end_seconds=item.end_seconds,
                    duration_seconds=item.duration_seconds,
                    transition_type=item.transition_type,
                    confidence=item.confidence,
                )
                for item in (record.__dict__.get("shots") or [])
            ],
            frames=[
                FramePlan(
                    timestamp_seconds=item.timestamp_seconds,
                    storage_path=item.storage_path,
                    width=item.width,
                    height=item.height,
                )
                for item in (record.__dict__.get("frames") or [])
            ],
            entities=[
                EntityPlan(
                    entity_type=item.entity_type,
                    label=item.label,
                    timestamp_seconds=item.timestamp_seconds,
                    confidence=item.confidence,
                )
                for item in (record.__dict__.get("entities") or [])
            ],
            activities=[
                ActivityPlan(
                    activity_type=item.activity_type,
                    start_seconds=item.start_seconds,
                    end_seconds=item.end_seconds,
                    confidence=item.confidence,
                    description=item.description,
                )
                for item in (record.__dict__.get("activities") or [])
            ],
            highlights=[
                HighlightPlan(
                    start_seconds=item.start_seconds,
                    end_seconds=item.end_seconds,
                    title=item.title,
                    reason=item.reason,
                    confidence=item.confidence,
                )
                for item in (record.__dict__.get("highlights") or [])
            ],
            ocr_entries=[
                OCRPlan(
                    detected_text=item.detected_text,
                    timestamp_seconds=item.timestamp_seconds,
                    confidence=item.confidence,
                )
                for item in (record.__dict__.get("ocr_entries") or [])
            ],
            speakers=[
                SpeakerPlan(
                    speaker_label=item.speaker_label,
                    start_seconds=item.start_seconds,
                    end_seconds=item.end_seconds,
                    segment_count=item.segment_count,
                )
                for item in (record.__dict__.get("speakers") or [])
            ],
            timeline=[
                TimelineEntryPlan(
                    timestamp_seconds=item.timestamp_seconds,
                    entry_type=item.entry_type,
                    title=item.title,
                    content=item.content,
                    rank=item.rank,
                )
                for item in (record.__dict__.get("timeline_entries") or [])
            ],
        )
