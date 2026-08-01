"""Story video repository."""
from __future__ import annotations

import json
import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session, selectinload

from app.ai.video_studio.schemas import VideoGenerationResult
from app.models.video import (
    SubtitleFile,
    VideoJob,
    VideoJobType,
    VideoProject,
    VideoProjectStatus,
    VideoRender,
    VideoScene,
    VideoSceneAsset,
    VideoScore,
)


class VideoProjectRepository:
    def __init__(self, session: AsyncSession | Session) -> None:
        self._session = session

    def _load_options(self):
        return (
            selectinload(VideoProject.scenes).selectinload(VideoScene.matched_assets),
            selectinload(VideoProject.renders),
            selectinload(VideoProject.subtitles),
            selectinload(VideoProject.jobs),
            selectinload(VideoProject.scores),
        )

    async def get_by_id_for_owner(
        self, video_project_id: uuid.UUID, owner_id: uuid.UUID
    ) -> VideoProject | None:
        from app.models.project import Project

        stmt = (
            select(VideoProject)
            .options(*self._load_options())
            .join(Project, VideoProject.project_id == Project.id)
            .where(VideoProject.id == video_project_id, Project.owner_id == owner_id)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_for_project(self, project_id: uuid.UUID, owner_id: uuid.UUID) -> list[VideoProject]:
        from app.models.project import Project

        stmt = (
            select(VideoProject)
            .options(*self._load_options())
            .join(Project, VideoProject.project_id == Project.id)
            .where(VideoProject.project_id == project_id, Project.owner_id == owner_id)
            .order_by(VideoProject.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    def get_by_id_sync(self, video_project_id: uuid.UUID) -> VideoProject | None:
        stmt = (
            select(VideoProject)
            .options(*self._load_options())
            .where(VideoProject.id == video_project_id)
        )
        return self._session.execute(stmt).scalar_one_or_none()

    async def create_pending(
        self,
        *,
        project_id: uuid.UUID,
        story_id: uuid.UUID,
        narration_id: uuid.UUID | None,
        template_type: str,
        aspect_ratios: list[str],
        resolution: str,
        brand: dict | None = None,
    ) -> VideoProject:
        record = VideoProject(
            project_id=project_id,
            story_id=story_id,
            narration_id=narration_id,
            template_type=template_type,
            aspect_ratios_json=json.dumps(aspect_ratios),
            resolution=resolution,
            brand_json=json.dumps(brand) if brand else None,
            status=VideoProjectStatus.PENDING.value,
            progress_percent=0,
        )
        self._session.add(record)
        await self._session.flush()
        self._session.add(
            VideoJob(
                video_project_id=record.id,
                job_type=VideoJobType.STORY_VIDEO_GENERATION.value,
                status=VideoProjectStatus.PENDING.value,
                progress_percent=0,
            )
        )
        await self._session.flush()
        await self._session.refresh(record)
        return record

    async def save_generation(self, record: VideoProject, result: VideoGenerationResult) -> VideoProject:
        await self._clear_children(record.id)
        record.video_plan_json = json.dumps(result.video_plan)
        for scene in result.scenes:
            scene_row = VideoScene(
                video_project_id=record.id,
                rank=scene.rank,
                title=scene.title,
                description=scene.description,
                narrative_section=scene.narrative_section,
                scene_type=scene.scene_type,
                duration_seconds=scene.duration_seconds,
                start_offset_seconds=scene.start_offset_seconds,
                text_overlay_json=json.dumps(scene.text_overlay) if scene.text_overlay else None,
                primary_asset_id=scene.primary_asset_id,
            )
            self._session.add(scene_row)
            await self._session.flush()
            for matched in scene.matched_assets:
                self._session.add(
                    VideoSceneAsset(
                        video_scene_id=scene_row.id,
                        asset_id=matched.asset_id,
                        match_score=matched.match_score,
                        match_reason=matched.match_reason,
                    )
                )
        for subtitle in result.subtitles:
            self._session.add(
                SubtitleFile(
                    video_project_id=record.id,
                    format=subtitle.format,
                    language=subtitle.language,
                    storage_path=subtitle.storage_path,
                )
            )
        for render in result.renders:
            self._session.add(
                VideoRender(
                    video_project_id=record.id,
                    render_type=render.render_type,
                    aspect_ratio=render.aspect_ratio,
                    resolution=render.resolution,
                    format=render.format,
                    storage_path=render.storage_path,
                    duration_seconds=render.duration_seconds,
                    file_size=render.file_size,
                    content_type=render.content_type,
                    width=render.width,
                    height=render.height,
                )
            )
        if result.score:
            self._session.add(
                VideoScore(
                    video_project_id=record.id,
                    scene_coverage=result.score.scene_coverage,
                    narration_alignment=result.score.narration_alignment,
                    text_visibility=result.score.text_visibility,
                    asset_utilization=result.score.asset_utilization,
                    story_flow=result.score.story_flow,
                    overall_score=result.score.overall_score,
                    analysis_notes=result.score.analysis_notes,
                )
            )
        record.status = VideoProjectStatus.COMPLETED.value
        record.progress_percent = 100
        record.error_message = None
        for job in record.__dict__.get("jobs") or []:
            job.status = VideoProjectStatus.COMPLETED.value
            job.progress_percent = 100
        await self._session.flush()
        await self._session.refresh(record)
        return record

    async def delete(self, record: VideoProject) -> None:
        await self._session.delete(record)

    def mark_processing_sync(self, record: VideoProject, progress: int = 40) -> None:
        record.status = VideoProjectStatus.PROCESSING.value
        record.progress_percent = progress
        record.error_message = None
        for job in record.jobs:
            job.status = VideoProjectStatus.PROCESSING.value
            job.progress_percent = progress
        self._session.flush()

    def save_generation_sync(self, record: VideoProject, result: VideoGenerationResult) -> VideoProject:
        self._clear_children_sync(record.id)
        record.video_plan_json = json.dumps(result.video_plan)
        for scene in result.scenes:
            scene_row = VideoScene(
                video_project_id=record.id,
                rank=scene.rank,
                title=scene.title,
                description=scene.description,
                narrative_section=scene.narrative_section,
                scene_type=scene.scene_type,
                duration_seconds=scene.duration_seconds,
                start_offset_seconds=scene.start_offset_seconds,
                text_overlay_json=json.dumps(scene.text_overlay) if scene.text_overlay else None,
                primary_asset_id=scene.primary_asset_id,
            )
            self._session.add(scene_row)
            self._session.flush()
            for matched in scene.matched_assets:
                self._session.add(
                    VideoSceneAsset(
                        video_scene_id=scene_row.id,
                        asset_id=matched.asset_id,
                        match_score=matched.match_score,
                        match_reason=matched.match_reason,
                    )
                )
        for subtitle in result.subtitles:
            self._session.add(
                SubtitleFile(
                    video_project_id=record.id,
                    format=subtitle.format,
                    language=subtitle.language,
                    storage_path=subtitle.storage_path,
                )
            )
        for render in result.renders:
            self._session.add(
                VideoRender(
                    video_project_id=record.id,
                    render_type=render.render_type,
                    aspect_ratio=render.aspect_ratio,
                    resolution=render.resolution,
                    format=render.format,
                    storage_path=render.storage_path,
                    duration_seconds=render.duration_seconds,
                    file_size=render.file_size,
                    content_type=render.content_type,
                    width=render.width,
                    height=render.height,
                )
            )
        if result.score:
            self._session.add(
                VideoScore(
                    video_project_id=record.id,
                    scene_coverage=result.score.scene_coverage,
                    narration_alignment=result.score.narration_alignment,
                    text_visibility=result.score.text_visibility,
                    asset_utilization=result.score.asset_utilization,
                    story_flow=result.score.story_flow,
                    overall_score=result.score.overall_score,
                    analysis_notes=result.score.analysis_notes,
                )
            )
        record.status = VideoProjectStatus.COMPLETED.value
        record.progress_percent = 100
        record.error_message = None
        for job in record.jobs:
            job.status = VideoProjectStatus.COMPLETED.value
            job.progress_percent = 100
        self._session.flush()
        self._session.refresh(record)
        return record

    def mark_failed_sync(self, record: VideoProject, error: str) -> None:
        record.status = VideoProjectStatus.FAILED.value
        record.error_message = error
        for job in record.jobs:
            job.status = VideoProjectStatus.FAILED.value
            job.error_message = error
        self._session.flush()

    async def _clear_children(self, video_project_id: uuid.UUID) -> None:
        scene_ids = (
            await self._session.scalars(
                select(VideoScene.id).where(VideoScene.video_project_id == video_project_id)
            )
        ).all()
        if scene_ids:
            await self._session.execute(
                delete(VideoSceneAsset).where(VideoSceneAsset.video_scene_id.in_(scene_ids))
            )
        await self._session.execute(delete(VideoScene).where(VideoScene.video_project_id == video_project_id))
        await self._session.execute(delete(VideoRender).where(VideoRender.video_project_id == video_project_id))
        await self._session.execute(delete(SubtitleFile).where(SubtitleFile.video_project_id == video_project_id))
        await self._session.execute(delete(VideoScore).where(VideoScore.video_project_id == video_project_id))

    def _clear_children_sync(self, video_project_id: uuid.UUID) -> None:
        scene_ids = self._session.scalars(
            select(VideoScene.id).where(VideoScene.video_project_id == video_project_id)
        ).all()
        if scene_ids:
            self._session.execute(delete(VideoSceneAsset).where(VideoSceneAsset.video_scene_id.in_(scene_ids)))
        self._session.execute(delete(VideoScene).where(VideoScene.video_project_id == video_project_id))
        self._session.execute(delete(VideoRender).where(VideoRender.video_project_id == video_project_id))
        self._session.execute(delete(SubtitleFile).where(SubtitleFile.video_project_id == video_project_id))
        self._session.execute(delete(VideoScore).where(VideoScore.video_project_id == video_project_id))
