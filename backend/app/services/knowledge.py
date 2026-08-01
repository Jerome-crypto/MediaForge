"""Knowledge application service."""
from __future__ import annotations

import uuid

from app.ai.knowledge.schemas import KnowledgeProfile, KnowledgeTopic
from app.ai.knowledge.service import KnowledgeGenerationService
from app.core.errors import NotFoundError, ValidationError
from app.models.knowledge import KnowledgeRecord
from app.repositories.knowledge import KnowledgeRepository
from app.repositories.transcript import TranscriptRepository
from app.schemas.knowledge import (
    AudienceProfileResponse,
    ContentIntentResponse,
    InsightResponse,
    KeyTakeawayResponse,
    KnowledgeEntityResponse,
    KnowledgeKeywordResponse,
    KnowledgeListResponse,
    KnowledgeRecordResponse,
    KnowledgeTopicResponse,
    QuoteResponse,
)


class KnowledgeService:
    def __init__(
        self,
        knowledge_repo: KnowledgeRepository,
        transcript_repo: TranscriptRepository,
        generator: KnowledgeGenerationService | None = None,
    ) -> None:
        self._knowledge = knowledge_repo
        self._transcripts = transcript_repo
        self._generator = generator or KnowledgeGenerationService()

    async def get_by_id(
        self, owner_id: uuid.UUID, knowledge_id: uuid.UUID
    ) -> KnowledgeRecordResponse:
        record = await self._knowledge.get_by_id_for_owner(knowledge_id, owner_id)
        if record is None:
            raise NotFoundError("knowledge record not found")
        return self._to_response(record)

    async def get_for_asset(
        self, owner_id: uuid.UUID, asset_id: uuid.UUID
    ) -> KnowledgeRecordResponse:
        record = await self._knowledge.get_by_asset_for_owner(asset_id, owner_id)
        if record is None:
            raise NotFoundError("knowledge record not found")
        return self._to_response(record)

    async def list_for_project(
        self, owner_id: uuid.UUID, project_id: uuid.UUID
    ) -> KnowledgeListResponse:
        items = await self._knowledge.list_for_project(project_id, owner_id)
        return KnowledgeListResponse(
            items=[self._to_response(r) for r in items],
            total=len(items),
        )

    async def regenerate(
        self,
        owner_id: uuid.UUID,
        knowledge_id: uuid.UUID,
        components: list[str],
    ) -> KnowledgeRecordResponse:
        record = await self._knowledge.get_by_id_for_owner(knowledge_id, owner_id)
        if record is None:
            raise NotFoundError("knowledge record not found")

        transcript = await self._transcripts.get_by_id_for_owner(
            record.transcript_id, owner_id
        )
        if transcript is None or not transcript.content:
            raise ValidationError("transcript content not available")

        valid = {"summary", "keywords", "topics", "entities", "classification", "insights"}
        requested = {c.lower() for c in components}
        if not requested.issubset(valid):
            raise ValidationError(f"invalid components. allowed: {sorted(valid)}")

        content = transcript.content
        profile = KnowledgeProfile(
            short_summary=record.short_summary or "",
            medium_summary=record.medium_summary or "",
            detailed_summary=record.detailed_summary or "",
        )

        if "summary" in requested:
            summaries = self._generator.regenerate_summary(content)
            profile.short_summary = summaries["short_summary"]
            profile.medium_summary = summaries["medium_summary"]
            profile.detailed_summary = summaries["detailed_summary"]

        if "keywords" in requested:
            profile.keywords = self._generator.regenerate_keywords(content)

        if "topics" in requested:
            profile.topics = self._generator.regenerate_topics(content)

        if "entities" in requested:
            profile.entities = self._generator.regenerate_entities(content)

        if "classification" in requested:
            cls = self._generator.regenerate_classification(content)
            profile.sentiment = cls.get("sentiment", record.sentiment or "neutral")
            profile.content_type = cls.get("content_type", record.content_type or "other")
            profile.audience_type = cls.get("audience_type", "general")
            profile.content_intent = cls.get("content_intent", "inform")
            profile.complexity_level = cls.get("complexity_level", "intermediate")
            profile.audience_level = cls.get("audience_level", "intermediate")

        if "insights" in requested:
            full = self._generator.generate_full(content, language=transcript.language)
            profile.key_takeaways = full.key_takeaways
            profile.frequently_mentioned_ideas = full.frequently_mentioned_ideas
            profile.action_items = full.action_items
            profile.recommendations = full.recommendations
            profile.important_quotes = full.important_quotes

        # Merge with existing data for partial updates
        if record.keywords and "keywords" not in requested:
            profile.keywords = [k.keyword for k in sorted(record.keywords, key=lambda x: x.rank)]
        if record.topics and "topics" not in requested:
            profile.topics = [
                KnowledgeTopic(name=t.topic, is_primary=t.is_primary) for t in record.topics
            ]
        if not profile.sentiment:
            profile.sentiment = record.sentiment or "neutral"
        if not profile.content_type:
            profile.content_type = record.content_type or "other"
        if record.audience_profile and "classification" not in requested:
            profile.audience_type = record.audience_profile.audience_type
        if record.content_intent_record and "classification" not in requested:
            profile.content_intent = record.content_intent_record.primary_intent

        await self._knowledge.save_profile(record, profile)
        refreshed = await self._knowledge.get_by_id_for_owner(knowledge_id, owner_id)
        assert refreshed is not None
        return self._to_response(refreshed)

    @staticmethod
    def _to_response(record: KnowledgeRecord) -> KnowledgeRecordResponse:
        return KnowledgeRecordResponse(
            id=record.id,
            asset_id=record.asset_id,
            project_id=record.project_id,
            transcript_id=record.transcript_id,
            short_summary=record.short_summary,
            medium_summary=record.medium_summary,
            detailed_summary=record.detailed_summary,
            sentiment=record.sentiment,
            content_type=record.content_type,
            language=record.language,
            complexity_level=record.complexity_level,
            audience_level=record.audience_level,
            status=record.status,
            progress_percent=record.progress_percent,
            generated_at=record.generated_at,
            audience_profile=(
                AudienceProfileResponse(audience_type=record.audience_profile.audience_type)
                if record.audience_profile
                else None
            ),
            content_intent=(
                ContentIntentResponse(primary_intent=record.content_intent_record.primary_intent)
                if record.content_intent_record
                else None
            ),
            keywords=[
                KnowledgeKeywordResponse(
                    id=k.id, keyword=k.keyword, rank=k.rank, score=k.score
                )
                for k in sorted(record.keywords, key=lambda x: x.rank)
            ],
            topics=[
                KnowledgeTopicResponse(id=t.id, topic=t.topic, is_primary=t.is_primary)
                for t in record.topics
            ],
            entities=[
                KnowledgeEntityResponse(
                    id=e.id, entity_type=e.entity_type, name=e.name, context=e.context
                )
                for e in record.entities
            ],
            key_takeaways=[
                KeyTakeawayResponse(id=kt.id, takeaway=kt.takeaway, rank=kt.rank)
                for kt in sorted(record.key_takeaways, key=lambda x: x.rank)
            ],
            insights=[
                InsightResponse(
                    id=i.id, insight_type=i.insight_type, content=i.content, rank=i.rank
                )
                for i in sorted(record.insights, key=lambda x: x.rank)
            ],
            quotes=[
                QuoteResponse(
                    id=q.id,
                    quote_text=q.quote_text,
                    speaker=q.speaker,
                    context=q.context,
                    rank=q.rank,
                )
                for q in sorted(record.quotes, key=lambda x: x.rank)
            ],
        )
