"""Content intelligence repository."""
from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session, selectinload

from app.models.content_intelligence import (
    ContentIntelligence,
    EntityMention,
    IntelligenceStatus,
    Keyword,
    Topic,
)


class ContentIntelligenceRepository:
    def __init__(self, session: AsyncSession | Session) -> None:
        self._session = session

    async def get_by_id_for_owner(
        self, intelligence_id: uuid.UUID, owner_id: uuid.UUID
    ) -> ContentIntelligence | None:
        from app.models.project import Project

        stmt = (
            select(ContentIntelligence)
            .options(
                selectinload(ContentIntelligence.keywords),
                selectinload(ContentIntelligence.topics),
                selectinload(ContentIntelligence.entity_mentions),
            )
            .join(Project, ContentIntelligence.project_id == Project.id)
            .where(ContentIntelligence.id == intelligence_id, Project.owner_id == owner_id)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_asset_for_owner(
        self, asset_id: uuid.UUID, owner_id: uuid.UUID
    ) -> ContentIntelligence | None:
        from app.models.project import Project

        stmt = (
            select(ContentIntelligence)
            .options(
                selectinload(ContentIntelligence.keywords),
                selectinload(ContentIntelligence.topics),
                selectinload(ContentIntelligence.entity_mentions),
            )
            .join(Project, ContentIntelligence.project_id == Project.id)
            .where(ContentIntelligence.asset_id == asset_id, Project.owner_id == owner_id)
            .order_by(ContentIntelligence.generated_at.desc())
            .limit(1)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_for_project(
        self, project_id: uuid.UUID, owner_id: uuid.UUID
    ) -> list[ContentIntelligence]:
        from app.models.project import Project

        stmt = (
            select(ContentIntelligence)
            .options(
                selectinload(ContentIntelligence.keywords),
                selectinload(ContentIntelligence.topics),
                selectinload(ContentIntelligence.entity_mentions),
            )
            .join(Project, ContentIntelligence.project_id == Project.id)
            .where(
                ContentIntelligence.project_id == project_id,
                Project.owner_id == owner_id,
            )
            .order_by(ContentIntelligence.generated_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    def get_by_transcript_sync(self, transcript_id: uuid.UUID) -> ContentIntelligence | None:
        stmt = select(ContentIntelligence).where(
            ContentIntelligence.transcript_id == transcript_id
        )
        return self._session.execute(stmt).scalar_one_or_none()

    def create_pending_sync(
        self,
        *,
        asset_id: uuid.UUID,
        project_id: uuid.UUID,
        transcript_id: uuid.UUID,
    ) -> ContentIntelligence:
        record = ContentIntelligence(
            asset_id=asset_id,
            project_id=project_id,
            transcript_id=transcript_id,
            status=IntelligenceStatus.PENDING.value,
        )
        self._session.add(record)
        self._session.flush()
        self._session.refresh(record)
        return record

    def save_analysis_sync(
        self,
        record: ContentIntelligence,
        *,
        summary: str,
        sentiment: str,
        content_type: str,
        language: str,
        estimated_read_time: int,
        keywords: list[tuple[str, int, float | None]],
        topics: list[tuple[str, bool]],
        entities: list[tuple[str, str, str | None]],
    ) -> ContentIntelligence:
        record.summary = summary
        record.sentiment = sentiment
        record.content_type = content_type
        record.language = language
        record.estimated_read_time = estimated_read_time
        record.status = IntelligenceStatus.COMPLETED.value
        record.error_message = None

        record.keywords.clear()
        for keyword, rank, score in keywords:
            record.keywords.append(Keyword(keyword=keyword, rank=rank, score=score))

        record.topics.clear()
        for topic, is_primary in topics:
            record.topics.append(Topic(topic=topic, is_primary=is_primary))

        record.entity_mentions.clear()
        for entity_type, name, context in entities:
            record.entity_mentions.append(
                EntityMention(entity_type=entity_type, name=name, context=context)
            )

        self._session.flush()
        self._session.refresh(record)
        return record

    def mark_failed_sync(self, record: ContentIntelligence, error: str) -> ContentIntelligence:
        record.status = IntelligenceStatus.FAILED.value
        record.error_message = error
        self._session.flush()
        self._session.refresh(record)
        return record

    def update_sync(self, record: ContentIntelligence) -> ContentIntelligence:
        self._session.flush()
        self._session.refresh(record)
        return record
