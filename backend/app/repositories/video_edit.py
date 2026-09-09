"""Repository for VideoEditJob records."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.video_edit_job import EditJobStatus, VideoEditJob


class VideoEditRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        *,
        asset_id: uuid.UUID,
        user_id: uuid.UUID,
        preset: str,
        remove_silences: bool,
        apply_bg_blur: bool,
        target_aspect_ratio: str | None,
        brand_caption_colour: str | None,
        motion_graphics_json: str | None = None,
        music_mood: str | None = None,
    ) -> VideoEditJob:
        job = VideoEditJob(
            asset_id=asset_id,
            user_id=user_id,
            preset=preset,
            remove_silences=remove_silences,
            apply_bg_blur=apply_bg_blur,
            target_aspect_ratio=target_aspect_ratio,
            brand_caption_colour=brand_caption_colour,
            motion_graphics_json=motion_graphics_json,
            music_mood=music_mood,
            status=EditJobStatus.QUEUED.value,
        )
        self._session.add(job)
        await self._session.flush()
        return job

    async def get(self, job_id: uuid.UUID, user_id: uuid.UUID) -> VideoEditJob | None:
        result = await self._session.execute(
            select(VideoEditJob).where(
                VideoEditJob.id == job_id,
                VideoEditJob.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_by_id(self, job_id: uuid.UUID) -> VideoEditJob | None:
        result = await self._session.execute(
            select(VideoEditJob).where(VideoEditJob.id == job_id)
        )
        return result.scalar_one_or_none()

    async def update_status(
        self,
        job: VideoEditJob,
        status: EditJobStatus,
        *,
        progress: int | None = None,
        error: str | None = None,
        output_asset_id: uuid.UUID | None = None,
        processing_seconds: float | None = None,
        silences_removed: int | None = None,
        captions_generated: int | None = None,
    ) -> VideoEditJob:
        job.status = status.value
        if progress is not None:
            job.progress_percent = progress
        if error is not None:
            job.error_message = error
        if output_asset_id is not None:
            job.output_asset_id = output_asset_id
        if processing_seconds is not None:
            job.processing_seconds = processing_seconds
        if silences_removed is not None:
            job.silences_removed = silences_removed
        if captions_generated is not None:
            job.captions_generated = captions_generated
        if status in (EditJobStatus.COMPLETED, EditJobStatus.FAILED):
            job.completed_at = datetime.now(timezone.utc)
        await self._session.flush()
        return job

    async def list_for_user(self, user_id: uuid.UUID, limit: int = 20) -> list[VideoEditJob]:
        result = await self._session.execute(
            select(VideoEditJob)
            .where(VideoEditJob.user_id == user_id)
            .order_by(VideoEditJob.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())
