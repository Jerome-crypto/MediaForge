"""Story repository."""
from __future__ import annotations

import json
import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session, selectinload

from app.ai.storytelling.schemas import StoryGenerationResult
from app.models.story import Story, StoryQuote, StoryScore, StoryStatus, StoryVersion


class StoryRepository:
    def __init__(self, session: AsyncSession | Session) -> None:
        self._session = session

    def _load_options(self):
        return (
            selectinload(Story.versions),
            selectinload(Story.quotes),
            selectinload(Story.scores),
        )

    async def get_by_id_for_owner(self, story_id: uuid.UUID, owner_id: uuid.UUID) -> Story | None:
        from app.models.project import Project

        stmt = (
            select(Story)
            .options(*self._load_options())
            .join(Project, Story.project_id == Project.id)
            .where(Story.id == story_id, Project.owner_id == owner_id)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_for_project(self, project_id: uuid.UUID, owner_id: uuid.UUID) -> list[Story]:
        from app.models.project import Project

        stmt = (
            select(Story)
            .options(*self._load_options())
            .join(Project, Story.project_id == Project.id)
            .where(Story.project_id == project_id, Project.owner_id == owner_id)
            .order_by(Story.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    def get_by_id_sync(self, story_id: uuid.UUID) -> Story | None:
        stmt = select(Story).options(*self._load_options()).where(Story.id == story_id)
        return self._session.execute(stmt).scalar_one_or_none()

    async def create_pending(
        self,
        *,
        project_id: uuid.UUID,
        knowledge_record_id: uuid.UUID | None = None,
        story_type: str,
        audience: str,
        framework_type: str,
    ) -> Story:
        record = Story(
            project_id=project_id,
            knowledge_record_id=knowledge_record_id,
            story_type=story_type,
            audience=audience,
            framework_type=framework_type,
            status=StoryStatus.PENDING.value,
            progress_percent=0,
        )
        self._session.add(record)
        await self._session.flush()
        await self._session.refresh(record)
        return record

    async def save_generation(self, record: Story, result: StoryGenerationResult) -> Story:
        await self._session.execute(delete(StoryVersion).where(StoryVersion.story_id == record.id))
        await self._session.execute(delete(StoryQuote).where(StoryQuote.story_id == record.id))
        await self._session.execute(delete(StoryScore).where(StoryScore.story_id == record.id))

        for version in result.versions:
            self._session.add(
                StoryVersion(
                    story_id=record.id,
                    version=version.version,
                    title=version.title,
                    content=version.content,
                    metadata_json=json.dumps(version.metadata) if version.metadata else None,
                )
            )
        for quote in result.quotes:
            self._session.add(
                StoryQuote(
                    story_id=record.id,
                    quote_type=quote.quote_type,
                    quote_text=quote.quote_text,
                    speaker=quote.speaker,
                    rank=quote.rank,
                )
            )
        if result.score is not None:
            self._session.add(
                StoryScore(
                    story_id=record.id,
                    clarity=result.score.clarity,
                    emotional_strength=result.score.emotional_strength,
                    narrative_flow=result.score.narrative_flow,
                    persuasiveness=result.score.persuasiveness,
                    completeness=result.score.completeness,
                    overall_score=result.score.overall_score,
                    analysis_notes=result.score.analysis_notes,
                )
            )

        record.framework_type = result.framework_type
        record.arc_beginning = result.arc_beginning
        record.arc_conflict = result.arc_conflict
        record.arc_challenge = result.arc_challenge
        record.arc_action = result.arc_action
        record.arc_result = result.arc_result
        record.arc_future_direction = result.arc_future_direction
        record.status = StoryStatus.COMPLETED.value
        record.progress_percent = 100
        record.error_message = None
        await self._session.flush()
        await self._session.refresh(record)
        return record

    async def update(self, record: Story) -> None:
        await self._session.flush()
        await self._session.refresh(record)

    async def delete(self, record: Story) -> None:
        await self._session.delete(record)

    def create_pending_sync(
        self,
        *,
        project_id: uuid.UUID,
        knowledge_record_id: uuid.UUID,
        story_type: str,
        audience: str,
        framework_type: str,
    ) -> Story:
        record = Story(
            project_id=project_id,
            knowledge_record_id=knowledge_record_id,
            story_type=story_type,
            audience=audience,
            framework_type=framework_type,
            status=StoryStatus.PENDING.value,
            progress_percent=0,
        )
        self._session.add(record)
        self._session.flush()
        self._session.refresh(record)
        return record

    def save_generation_sync(self, record: Story, result: StoryGenerationResult) -> Story:
        self._session.execute(delete(StoryVersion).where(StoryVersion.story_id == record.id))
        self._session.execute(delete(StoryQuote).where(StoryQuote.story_id == record.id))
        self._session.execute(delete(StoryScore).where(StoryScore.story_id == record.id))
        for version in result.versions:
            self._session.add(
                StoryVersion(
                    story_id=record.id,
                    version=version.version,
                    title=version.title,
                    content=version.content,
                    metadata_json=json.dumps(version.metadata) if version.metadata else None,
                )
            )
        for quote in result.quotes:
            self._session.add(
                StoryQuote(
                    story_id=record.id,
                    quote_type=quote.quote_type,
                    quote_text=quote.quote_text,
                    speaker=quote.speaker,
                    rank=quote.rank,
                )
            )
        if result.score:
            self._session.add(
                StoryScore(
                    story_id=record.id,
                    clarity=result.score.clarity,
                    emotional_strength=result.score.emotional_strength,
                    narrative_flow=result.score.narrative_flow,
                    persuasiveness=result.score.persuasiveness,
                    completeness=result.score.completeness,
                    overall_score=result.score.overall_score,
                    analysis_notes=result.score.analysis_notes,
                )
            )
        record.framework_type = result.framework_type
        record.arc_beginning = result.arc_beginning
        record.arc_conflict = result.arc_conflict
        record.arc_challenge = result.arc_challenge
        record.arc_action = result.arc_action
        record.arc_result = result.arc_result
        record.arc_future_direction = result.arc_future_direction
        record.status = StoryStatus.COMPLETED.value
        record.progress_percent = 100
        record.error_message = None
        self._session.flush()
        self._session.refresh(record)
        return record

    def mark_processing_sync(self, record: Story, progress: int = 50) -> None:
        record.status = StoryStatus.PROCESSING.value
        record.progress_percent = progress
        record.error_message = None
        self._session.flush()

    def mark_failed_sync(self, record: Story, error: str) -> None:
        record.status = StoryStatus.FAILED.value
        record.error_message = error
        self._session.flush()
