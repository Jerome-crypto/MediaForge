"""Media intelligence repository."""
from __future__ import annotations

import json
import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session, selectinload

from app.ai.media_intelligence.schemas import MediaAnalysisResult
from app.models.media_intelligence import (
    MediaActivity,
    MediaEntity,
    MediaFrame,
    MediaHighlight,
    MediaIntelligenceJob,
    MediaIntelligenceJobType,
    MediaIntelligenceRecord,
    MediaIntelligenceStatus,
    MediaOCR,
    MediaScene,
    MediaShot,
    MediaSpeaker,
    MediaTimelineEntry,
)


class MediaIntelligenceRepository:
    def __init__(self, session: AsyncSession | Session) -> None:
        self._session = session

    def _load_options(self):
        return (
            selectinload(MediaIntelligenceRecord.scenes),
            selectinload(MediaIntelligenceRecord.shots),
            selectinload(MediaIntelligenceRecord.frames),
            selectinload(MediaIntelligenceRecord.entities),
            selectinload(MediaIntelligenceRecord.activities),
            selectinload(MediaIntelligenceRecord.highlights),
            selectinload(MediaIntelligenceRecord.ocr_entries),
            selectinload(MediaIntelligenceRecord.speakers),
            selectinload(MediaIntelligenceRecord.timeline_entries),
            selectinload(MediaIntelligenceRecord.jobs),
        )

    async def get_by_asset_for_owner(
        self, asset_id: uuid.UUID, owner_id: uuid.UUID
    ) -> MediaIntelligenceRecord | None:
        from app.models.project import Project

        stmt = (
            select(MediaIntelligenceRecord)
            .options(*self._load_options())
            .join(Project, MediaIntelligenceRecord.project_id == Project.id)
            .where(MediaIntelligenceRecord.asset_id == asset_id, Project.owner_id == owner_id)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_for_owner(
        self, record_id: uuid.UUID, owner_id: uuid.UUID
    ) -> MediaIntelligenceRecord | None:
        from app.models.project import Project

        stmt = (
            select(MediaIntelligenceRecord)
            .options(*self._load_options())
            .join(Project, MediaIntelligenceRecord.project_id == Project.id)
            .where(MediaIntelligenceRecord.id == record_id, Project.owner_id == owner_id)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    def get_by_asset_sync(self, asset_id: uuid.UUID) -> MediaIntelligenceRecord | None:
        stmt = (
            select(MediaIntelligenceRecord)
            .options(*self._load_options())
            .where(MediaIntelligenceRecord.asset_id == asset_id)
        )
        return self._session.execute(stmt).scalar_one_or_none()

    def create_pending_sync(self, *, asset_id: uuid.UUID, project_id: uuid.UUID) -> MediaIntelligenceRecord:
        record = MediaIntelligenceRecord(
            asset_id=asset_id,
            project_id=project_id,
            status=MediaIntelligenceStatus.PENDING.value,
            progress_percent=0,
        )
        self._session.add(record)
        self._session.flush()
        self._add_jobs(record)
        self._session.flush()
        self._session.refresh(record)
        return record

    async def create_pending(self, *, asset_id: uuid.UUID, project_id: uuid.UUID) -> MediaIntelligenceRecord:
        record = MediaIntelligenceRecord(
            asset_id=asset_id,
            project_id=project_id,
            status=MediaIntelligenceStatus.PENDING.value,
            progress_percent=0,
        )
        self._session.add(record)
        await self._session.flush()
        self._add_jobs(record)
        await self._session.flush()
        await self._session.refresh(record)
        return record

    def _add_jobs(self, record: MediaIntelligenceRecord) -> None:
        for job_type in MediaIntelligenceJobType:
            self._session.add(
                MediaIntelligenceJob(
                    media_record_id=record.id,
                    job_type=job_type.value,
                    status=MediaIntelligenceStatus.PENDING.value,
                    progress_percent=0,
                )
            )

    def mark_processing_sync(self, record: MediaIntelligenceRecord, progress: int = 20) -> None:
        record.status = MediaIntelligenceStatus.PROCESSING.value
        record.progress_percent = progress
        record.error_message = None
        for job in record.__dict__.get("jobs") or []:
            job.status = MediaIntelligenceStatus.PROCESSING.value
            job.progress_percent = progress
        self._session.flush()

    def save_analysis_sync(
        self, record: MediaIntelligenceRecord, analysis: MediaAnalysisResult
    ) -> MediaIntelligenceRecord:
        return self._apply_analysis(record, analysis)

    async def save_analysis(
        self, record: MediaIntelligenceRecord, analysis: MediaAnalysisResult
    ) -> MediaIntelligenceRecord:
        await self._clear_children(record.id)
        record.duration_seconds = analysis.duration_seconds
        scene_id_by_rank: dict[int, uuid.UUID] = {}

        for scene in analysis.scenes:
            row = MediaScene(
                media_record_id=record.id,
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
            self._session.add(row)
            await self._session.flush()
            scene_id_by_rank[scene.rank] = row.id

        for highlight in analysis.highlights:
            self._session.add(
                MediaHighlight(
                    media_record_id=record.id,
                    start_seconds=highlight.start_seconds,
                    end_seconds=highlight.end_seconds,
                    title=highlight.title,
                    reason=highlight.reason,
                    confidence=highlight.confidence,
                )
            )
        for ocr in analysis.ocr_entries:
            self._session.add(
                MediaOCR(
                    media_record_id=record.id,
                    detected_text=ocr.detected_text,
                    timestamp_seconds=ocr.timestamp_seconds,
                    confidence=ocr.confidence,
                )
            )
        for speaker in analysis.speakers:
            self._session.add(
                MediaSpeaker(
                    media_record_id=record.id,
                    speaker_label=speaker.speaker_label,
                    start_seconds=speaker.start_seconds,
                    end_seconds=speaker.end_seconds,
                    segment_count=speaker.segment_count,
                )
            )
        for entry in analysis.timeline:
            self._session.add(
                MediaTimelineEntry(
                    media_record_id=record.id,
                    timestamp_seconds=entry.timestamp_seconds,
                    entry_type=entry.entry_type,
                    title=entry.title,
                    content=entry.content,
                    metadata_json=json.dumps(entry.metadata) if entry.metadata else None,
                    rank=entry.rank,
                )
            )
        for activity in analysis.activities:
            self._session.add(
                MediaActivity(
                    media_record_id=record.id,
                    activity_type=activity.activity_type,
                    start_seconds=activity.start_seconds,
                    end_seconds=activity.end_seconds,
                    confidence=activity.confidence,
                    description=activity.description,
                )
            )

        record.status = MediaIntelligenceStatus.COMPLETED.value
        record.progress_percent = 100
        record.error_message = None
        for job in record.__dict__.get("jobs") or []:
            job.status = MediaIntelligenceStatus.COMPLETED.value
            job.progress_percent = 100
        await self._session.flush()
        await self._session.refresh(record)
        return record

    def _apply_analysis(
        self, record: MediaIntelligenceRecord, analysis: MediaAnalysisResult
    ) -> MediaIntelligenceRecord:
        self._clear_children_sync(record.id)
        record.duration_seconds = analysis.duration_seconds
        scene_id_by_rank: dict[int, uuid.UUID] = {}

        for scene in analysis.scenes:
            row = MediaScene(
                media_record_id=record.id,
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
            self._session.add(row)
            self._session.flush()
            scene_id_by_rank[scene.rank] = row.id

        for shot in analysis.shots:
            scene_id = scene_id_by_rank.get(shot.scene_rank) if shot.scene_rank else None
            self._session.add(
                MediaShot(
                    media_record_id=record.id,
                    scene_id=scene_id,
                    rank=shot.rank,
                    start_seconds=shot.start_seconds,
                    end_seconds=shot.end_seconds,
                    duration_seconds=shot.duration_seconds,
                    transition_type=shot.transition_type,
                    confidence=shot.confidence,
                )
            )

        for frame in analysis.frames:
            scene_id = scene_id_by_rank.get(frame.scene_rank) if frame.scene_rank else None
            self._session.add(
                MediaFrame(
                    media_record_id=record.id,
                    scene_id=scene_id,
                    timestamp_seconds=frame.timestamp_seconds,
                    storage_path=frame.storage_path,
                    width=frame.width,
                    height=frame.height,
                    metadata_json=json.dumps(frame.metadata) if frame.metadata else None,
                )
            )

        for entity in analysis.entities:
            self._session.add(
                MediaEntity(
                    media_record_id=record.id,
                    entity_type=entity.entity_type,
                    label=entity.label,
                    timestamp_seconds=entity.timestamp_seconds,
                    confidence=entity.confidence,
                )
            )

        for activity in analysis.activities:
            self._session.add(
                MediaActivity(
                    media_record_id=record.id,
                    activity_type=activity.activity_type,
                    start_seconds=activity.start_seconds,
                    end_seconds=activity.end_seconds,
                    confidence=activity.confidence,
                    description=activity.description,
                )
            )

        for highlight in analysis.highlights:
            self._session.add(
                MediaHighlight(
                    media_record_id=record.id,
                    start_seconds=highlight.start_seconds,
                    end_seconds=highlight.end_seconds,
                    title=highlight.title,
                    reason=highlight.reason,
                    confidence=highlight.confidence,
                )
            )

        for ocr in analysis.ocr_entries:
            self._session.add(
                MediaOCR(
                    media_record_id=record.id,
                    detected_text=ocr.detected_text,
                    timestamp_seconds=ocr.timestamp_seconds,
                    confidence=ocr.confidence,
                )
            )

        for speaker in analysis.speakers:
            self._session.add(
                MediaSpeaker(
                    media_record_id=record.id,
                    speaker_label=speaker.speaker_label,
                    start_seconds=speaker.start_seconds,
                    end_seconds=speaker.end_seconds,
                    segment_count=speaker.segment_count,
                )
            )

        for entry in analysis.timeline:
            self._session.add(
                MediaTimelineEntry(
                    media_record_id=record.id,
                    timestamp_seconds=entry.timestamp_seconds,
                    entry_type=entry.entry_type,
                    title=entry.title,
                    content=entry.content,
                    metadata_json=json.dumps(entry.metadata) if entry.metadata else None,
                    rank=entry.rank,
                )
            )

        record.status = MediaIntelligenceStatus.COMPLETED.value
        record.progress_percent = 100
        record.error_message = None
        for job in record.__dict__.get("jobs") or []:
            job.status = MediaIntelligenceStatus.COMPLETED.value
            job.progress_percent = 100
        self._session.flush()
        self._session.refresh(record)
        return record

    def mark_failed_sync(self, record: MediaIntelligenceRecord, error: str) -> None:
        record.status = MediaIntelligenceStatus.FAILED.value
        record.error_message = error
        for job in record.__dict__.get("jobs") or []:
            job.status = MediaIntelligenceStatus.FAILED.value
            job.error_message = error
        self._session.flush()

    async def _clear_children(self, record_id: uuid.UUID) -> None:
        await self._session.execute(delete(MediaShot).where(MediaShot.media_record_id == record_id))
        await self._session.execute(delete(MediaFrame).where(MediaFrame.media_record_id == record_id))
        await self._session.execute(delete(MediaScene).where(MediaScene.media_record_id == record_id))
        await self._session.execute(delete(MediaEntity).where(MediaEntity.media_record_id == record_id))
        await self._session.execute(delete(MediaActivity).where(MediaActivity.media_record_id == record_id))
        await self._session.execute(delete(MediaHighlight).where(MediaHighlight.media_record_id == record_id))
        await self._session.execute(delete(MediaOCR).where(MediaOCR.media_record_id == record_id))
        await self._session.execute(delete(MediaSpeaker).where(MediaSpeaker.media_record_id == record_id))
        await self._session.execute(
            delete(MediaTimelineEntry).where(MediaTimelineEntry.media_record_id == record_id)
        )

    def _clear_children_sync(self, record_id: uuid.UUID) -> None:
        self._session.execute(delete(MediaShot).where(MediaShot.media_record_id == record_id))
        self._session.execute(delete(MediaFrame).where(MediaFrame.media_record_id == record_id))
        self._session.execute(delete(MediaScene).where(MediaScene.media_record_id == record_id))
        self._session.execute(delete(MediaEntity).where(MediaEntity.media_record_id == record_id))
        self._session.execute(delete(MediaActivity).where(MediaActivity.media_record_id == record_id))
        self._session.execute(delete(MediaHighlight).where(MediaHighlight.media_record_id == record_id))
        self._session.execute(delete(MediaOCR).where(MediaOCR.media_record_id == record_id))
        self._session.execute(delete(MediaSpeaker).where(MediaSpeaker.media_record_id == record_id))
        self._session.execute(
            delete(MediaTimelineEntry).where(MediaTimelineEntry.media_record_id == record_id)
        )
