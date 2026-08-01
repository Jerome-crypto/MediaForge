"""Content intelligence service."""
from __future__ import annotations

import uuid

from app.core.errors import NotFoundError
from app.models.content_intelligence import ContentIntelligence
from app.repositories.content_intelligence import ContentIntelligenceRepository
from app.schemas.content_intelligence import (
    ContentIntelligenceListResponse,
    ContentIntelligenceResponse,
    EntityMentionResponse,
    KeywordResponse,
    TopicResponse,
)


class ContentIntelligenceService:
    def __init__(self, intelligence_repo: ContentIntelligenceRepository) -> None:
        self._intelligence = intelligence_repo

    async def get_for_project(
        self, owner_id: uuid.UUID, project_id: uuid.UUID
    ) -> ContentIntelligenceListResponse:
        items = await self._intelligence.list_for_project(project_id, owner_id)
        return ContentIntelligenceListResponse(
            items=[self._to_response(r) for r in items],
            total=len(items),
        )

    async def get_for_asset(
        self, owner_id: uuid.UUID, asset_id: uuid.UUID
    ) -> ContentIntelligenceResponse:
        record = await self._intelligence.get_by_asset_for_owner(asset_id, owner_id)
        if record is None:
            raise NotFoundError("content intelligence not found")
        return self._to_response(record)

    @staticmethod
    def _to_response(record: ContentIntelligence) -> ContentIntelligenceResponse:
        return ContentIntelligenceResponse(
            id=record.id,
            asset_id=record.asset_id,
            project_id=record.project_id,
            transcript_id=record.transcript_id,
            summary=record.summary,
            sentiment=record.sentiment,
            content_type=record.content_type,
            language=record.language,
            estimated_read_time=record.estimated_read_time,
            status=record.status,
            generated_at=record.generated_at,
            keywords=[
                KeywordResponse(
                    id=k.id, keyword=k.keyword, rank=k.rank, score=k.score
                )
                for k in sorted(record.keywords, key=lambda x: x.rank)
            ],
            topics=[
                TopicResponse(id=t.id, topic=t.topic, is_primary=t.is_primary)
                for t in record.topics
            ],
            entities=[
                EntityMentionResponse(
                    id=e.id,
                    entity_type=e.entity_type,
                    name=e.name,
                    context=e.context,
                )
                for e in record.entity_mentions
            ],
        )
