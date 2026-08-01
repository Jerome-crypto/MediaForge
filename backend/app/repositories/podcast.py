"""Podcast repository."""
from __future__ import annotations

import json
import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session, selectinload

from app.ai.podcast.schemas import PodcastGenerationResult
from app.models.podcast import (
    Podcast,
    PodcastChapter,
    PodcastEpisode,
    PodcastScore,
    PodcastScript,
    PodcastShowNotes,
    PodcastStatus,
)


class PodcastRepository:
    def __init__(self, session: AsyncSession | Session) -> None:
        self._session = session

    def _load_options(self):
        return (
            selectinload(Podcast.episode),
            selectinload(Podcast.scripts),
            selectinload(Podcast.chapters),
            selectinload(Podcast.show_notes),
            selectinload(Podcast.scores),
        )

    async def get_by_id_for_owner(self, podcast_id: uuid.UUID, owner_id: uuid.UUID) -> Podcast | None:
        from app.models.project import Project

        stmt = (
            select(Podcast)
            .options(*self._load_options())
            .join(Project, Podcast.project_id == Project.id)
            .where(Podcast.id == podcast_id, Project.owner_id == owner_id)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_for_project(self, project_id: uuid.UUID, owner_id: uuid.UUID) -> list[Podcast]:
        from app.models.project import Project

        stmt = (
            select(Podcast)
            .options(*self._load_options())
            .join(Project, Podcast.project_id == Project.id)
            .where(Podcast.project_id == project_id, Project.owner_id == owner_id)
            .order_by(Podcast.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    def get_by_id_sync(self, podcast_id: uuid.UUID) -> Podcast | None:
        stmt = select(Podcast).options(*self._load_options()).where(Podcast.id == podcast_id)
        return self._session.execute(stmt).scalar_one_or_none()

    async def create_pending(
        self,
        *,
        project_id: uuid.UUID,
        knowledge_record_id: uuid.UUID,
        podcast_format: str,
        audience: str,
        template_type: str,
        story_id: uuid.UUID | None = None,
    ) -> Podcast:
        record = Podcast(
            project_id=project_id,
            knowledge_record_id=knowledge_record_id,
            story_id=story_id,
            podcast_format=podcast_format,
            audience=audience,
            template_type=template_type,
            status=PodcastStatus.PENDING.value,
            progress_percent=0,
        )
        self._session.add(record)
        await self._session.flush()
        await self._session.refresh(record)
        return record

    async def save_generation(self, record: Podcast, result: PodcastGenerationResult) -> Podcast:
        await self._clear_children(record.id)
        self._session.add(
            PodcastEpisode(
                podcast_id=record.id,
                working_title=result.working_title,
                title_options_json=json.dumps(result.title_options),
                descriptions_json=json.dumps(result.descriptions),
                key_takeaways_json=json.dumps(result.key_takeaways),
                outline_json=json.dumps(result.outline),
                interview_questions_json=json.dumps(result.interview_questions),
            )
        )
        for script in result.scripts:
            self._session.add(
                PodcastScript(
                    podcast_id=record.id,
                    script_type=script.script_type,
                    content=script.content,
                    metadata_json=json.dumps(script.metadata) if script.metadata else None,
                )
            )
        for chapter in result.chapters:
            self._session.add(
                PodcastChapter(
                    podcast_id=record.id,
                    timestamp_label=chapter.timestamp_label,
                    title=chapter.title,
                    description=chapter.description,
                    rank=chapter.rank,
                )
            )
        if result.show_notes_content:
            self._session.add(
                PodcastShowNotes(
                    podcast_id=record.id,
                    content=result.show_notes_content,
                    metadata_json=json.dumps(result.show_notes_metadata) if result.show_notes_metadata else None,
                )
            )
        if result.score:
            self._session.add(
                PodcastScore(
                    podcast_id=record.id,
                    structure=result.score.structure,
                    clarity=result.score.clarity,
                    engagement=result.score.engagement,
                    flow=result.score.flow,
                    audience_fit=result.score.audience_fit,
                    overall_score=result.score.overall_score,
                    analysis_notes=result.score.analysis_notes,
                )
            )
        record.status = PodcastStatus.COMPLETED.value
        record.progress_percent = 100
        record.error_message = None
        await self._session.flush()
        await self._session.refresh(record)
        return record

    async def update(self, record: Podcast) -> None:
        await self._session.flush()
        await self._session.refresh(record)

    async def delete(self, record: Podcast) -> None:
        await self._session.delete(record)

    def create_pending_sync(
        self,
        *,
        project_id: uuid.UUID,
        knowledge_record_id: uuid.UUID,
        podcast_format: str,
        audience: str,
        template_type: str,
        story_id: uuid.UUID | None = None,
    ) -> Podcast:
        record = Podcast(
            project_id=project_id,
            knowledge_record_id=knowledge_record_id,
            story_id=story_id,
            podcast_format=podcast_format,
            audience=audience,
            template_type=template_type,
            status=PodcastStatus.PENDING.value,
            progress_percent=0,
        )
        self._session.add(record)
        self._session.flush()
        self._session.refresh(record)
        return record

    def save_generation_sync(self, record: Podcast, result: PodcastGenerationResult) -> Podcast:
        self._clear_children_sync(record.id)
        self._session.add(
            PodcastEpisode(
                podcast_id=record.id,
                working_title=result.working_title,
                title_options_json=json.dumps(result.title_options),
                descriptions_json=json.dumps(result.descriptions),
                key_takeaways_json=json.dumps(result.key_takeaways),
                outline_json=json.dumps(result.outline),
                interview_questions_json=json.dumps(result.interview_questions),
            )
        )
        for script in result.scripts:
            self._session.add(
                PodcastScript(
                    podcast_id=record.id,
                    script_type=script.script_type,
                    content=script.content,
                    metadata_json=json.dumps(script.metadata) if script.metadata else None,
                )
            )
        for chapter in result.chapters:
            self._session.add(
                PodcastChapter(
                    podcast_id=record.id,
                    timestamp_label=chapter.timestamp_label,
                    title=chapter.title,
                    description=chapter.description,
                    rank=chapter.rank,
                )
            )
        if result.show_notes_content:
            self._session.add(
                PodcastShowNotes(
                    podcast_id=record.id,
                    content=result.show_notes_content,
                    metadata_json=json.dumps(result.show_notes_metadata) if result.show_notes_metadata else None,
                )
            )
        if result.score:
            self._session.add(
                PodcastScore(
                    podcast_id=record.id,
                    structure=result.score.structure,
                    clarity=result.score.clarity,
                    engagement=result.score.engagement,
                    flow=result.score.flow,
                    audience_fit=result.score.audience_fit,
                    overall_score=result.score.overall_score,
                    analysis_notes=result.score.analysis_notes,
                )
            )
        record.status = PodcastStatus.COMPLETED.value
        record.progress_percent = 100
        record.error_message = None
        self._session.flush()
        self._session.refresh(record)
        return record

    def mark_processing_sync(self, record: Podcast, progress: int = 50) -> None:
        record.status = PodcastStatus.PROCESSING.value
        record.progress_percent = progress
        record.error_message = None
        self._session.flush()

    def mark_failed_sync(self, record: Podcast, error: str) -> None:
        record.status = PodcastStatus.FAILED.value
        record.error_message = error
        self._session.flush()

    async def _clear_children(self, podcast_id: uuid.UUID) -> None:
        await self._session.execute(delete(PodcastEpisode).where(PodcastEpisode.podcast_id == podcast_id))
        await self._session.execute(delete(PodcastScript).where(PodcastScript.podcast_id == podcast_id))
        await self._session.execute(delete(PodcastChapter).where(PodcastChapter.podcast_id == podcast_id))
        await self._session.execute(delete(PodcastShowNotes).where(PodcastShowNotes.podcast_id == podcast_id))
        await self._session.execute(delete(PodcastScore).where(PodcastScore.podcast_id == podcast_id))

    def _clear_children_sync(self, podcast_id: uuid.UUID) -> None:
        self._session.execute(delete(PodcastEpisode).where(PodcastEpisode.podcast_id == podcast_id))
        self._session.execute(delete(PodcastScript).where(PodcastScript.podcast_id == podcast_id))
        self._session.execute(delete(PodcastChapter).where(PodcastChapter.podcast_id == podcast_id))
        self._session.execute(delete(PodcastShowNotes).where(PodcastShowNotes.podcast_id == podcast_id))
        self._session.execute(delete(PodcastScore).where(PodcastScore.podcast_id == podcast_id))
