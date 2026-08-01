"""Knowledge record repository."""
from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session, selectinload

from app.ai.knowledge.schemas import KnowledgeProfile
from app.models.knowledge import (
    AudienceProfile,
    ContentIntentRecord,
    Insight,
    KeyTakeaway,
    KnowledgeEntity,
    KnowledgeKeyword,
    KnowledgeRecord,
    KnowledgeStatus,
    KnowledgeTopic,
    Quote,
)


class KnowledgeRepository:
    def __init__(self, session: AsyncSession | Session) -> None:
        self._session = session

    def _load_options(self):
        return (
            selectinload(KnowledgeRecord.audience_profile),
            selectinload(KnowledgeRecord.content_intent_record),
            selectinload(KnowledgeRecord.keywords),
            selectinload(KnowledgeRecord.topics),
            selectinload(KnowledgeRecord.entities),
            selectinload(KnowledgeRecord.key_takeaways),
            selectinload(KnowledgeRecord.insights),
            selectinload(KnowledgeRecord.quotes),
        )

    async def get_by_id_for_owner(
        self, knowledge_id: uuid.UUID, owner_id: uuid.UUID
    ) -> KnowledgeRecord | None:
        from app.models.project import Project

        stmt = (
            select(KnowledgeRecord)
            .options(*self._load_options())
            .join(Project, KnowledgeRecord.project_id == Project.id)
            .where(KnowledgeRecord.id == knowledge_id, Project.owner_id == owner_id)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_asset_for_owner(
        self, asset_id: uuid.UUID, owner_id: uuid.UUID
    ) -> KnowledgeRecord | None:
        from app.models.project import Project

        stmt = (
            select(KnowledgeRecord)
            .options(*self._load_options())
            .join(Project, KnowledgeRecord.project_id == Project.id)
            .where(KnowledgeRecord.asset_id == asset_id, Project.owner_id == owner_id)
            .order_by(KnowledgeRecord.generated_at.desc())
            .limit(1)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_for_project(
        self, project_id: uuid.UUID, owner_id: uuid.UUID
    ) -> list[KnowledgeRecord]:
        from app.models.project import Project

        stmt = (
            select(KnowledgeRecord)
            .options(*self._load_options())
            .join(Project, KnowledgeRecord.project_id == Project.id)
            .where(KnowledgeRecord.project_id == project_id, Project.owner_id == owner_id)
            .order_by(KnowledgeRecord.generated_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    def get_by_transcript_sync(self, transcript_id: uuid.UUID) -> KnowledgeRecord | None:
        stmt = select(KnowledgeRecord).where(KnowledgeRecord.transcript_id == transcript_id)
        return self._session.execute(stmt).scalar_one_or_none()

    def get_by_id_sync(self, knowledge_id: uuid.UUID) -> KnowledgeRecord | None:
        stmt = (
            select(KnowledgeRecord)
            .options(*self._load_options())
            .where(KnowledgeRecord.id == knowledge_id)
        )
        return self._session.execute(stmt).scalar_one_or_none()

    def create_pending_sync(
        self,
        *,
        asset_id: uuid.UUID,
        project_id: uuid.UUID,
        transcript_id: uuid.UUID,
    ) -> KnowledgeRecord:
        record = KnowledgeRecord(
            asset_id=asset_id,
            project_id=project_id,
            transcript_id=transcript_id,
            status=KnowledgeStatus.PENDING.value,
            progress_percent=0,
        )
        self._session.add(record)
        self._session.flush()
        self._session.refresh(record)
        return record

    def _apply_profile(self, record: KnowledgeRecord, profile: KnowledgeProfile) -> None:
        record.short_summary = profile.short_summary
        record.medium_summary = profile.medium_summary
        record.detailed_summary = profile.detailed_summary
        record.sentiment = profile.sentiment
        record.content_type = profile.content_type
        record.language = profile.language
        record.complexity_level = profile.complexity_level
        record.audience_level = profile.audience_level
        record.status = KnowledgeStatus.COMPLETED.value
        record.progress_percent = 100
        record.error_message = None

        if record.audience_profile:
            record.audience_profile.audience_type = profile.audience_type
        else:
            record.audience_profile = AudienceProfile(audience_type=profile.audience_type)

        if record.content_intent_record:
            record.content_intent_record.primary_intent = profile.content_intent
        else:
            record.content_intent_record = ContentIntentRecord(
                primary_intent=profile.content_intent
            )

        record.keywords.clear()
        for idx, kw in enumerate(profile.keywords, start=1):
            record.keywords.append(
                KnowledgeKeyword(keyword=kw, rank=idx, score=1.0 - idx * 0.05)
            )

        record.topics.clear()
        for t in profile.topics:
            record.topics.append(KnowledgeTopic(topic=t.name, is_primary=t.is_primary))

        record.entities.clear()
        for e in profile.entities:
            record.entities.append(
                KnowledgeEntity(entity_type=e.entity_type, name=e.name, context=e.context)
            )

        record.key_takeaways.clear()
        for idx, takeaway in enumerate(profile.key_takeaways, start=1):
            record.key_takeaways.append(KeyTakeaway(takeaway=takeaway, rank=idx))

        record.insights.clear()
        rank = 1
        for idea in profile.frequently_mentioned_ideas:
            record.insights.append(
                Insight(insight_type="frequently_mentioned_idea", content=idea, rank=rank)
            )
            rank += 1
        for action in profile.action_items:
            record.insights.append(
                Insight(insight_type="action_item", content=action, rank=rank)
            )
            rank += 1
        for rec in profile.recommendations:
            record.insights.append(
                Insight(insight_type="recommendation", content=rec, rank=rank)
            )
            rank += 1

        record.quotes.clear()
        for idx, q in enumerate(profile.important_quotes, start=1):
            record.quotes.append(
                Quote(
                    quote_text=q.text,
                    speaker=q.speaker,
                    context=q.context,
                    rank=idx,
                )
            )

    def save_profile_sync(self, record: KnowledgeRecord, profile: KnowledgeProfile) -> KnowledgeRecord:
        self._apply_profile(record, profile)
        self._session.flush()
        self._session.refresh(record)
        return record

    async def save_profile(
        self, record: KnowledgeRecord, profile: KnowledgeProfile
    ) -> KnowledgeRecord:
        self._apply_profile(record, profile)
        await self._session.flush()
        await self._session.refresh(record)
        return record

    def mark_failed_sync(self, record: KnowledgeRecord, error: str) -> KnowledgeRecord:
        record.status = KnowledgeStatus.FAILED.value
        record.error_message = error
        self._session.flush()
        self._session.refresh(record)
        return record

    def update_sync(self, record: KnowledgeRecord) -> KnowledgeRecord:
        self._session.flush()
        self._session.refresh(record)
        return record
