"""Storytelling application service."""
from __future__ import annotations

import uuid

from app.ai.storytelling.engine import NarrativeEngine
from app.core.errors import NotFoundError, ValidationError
from app.models.knowledge import KnowledgeStatus
from app.models.story import Story, StoryAudience, StoryFrameworkType, StoryStatus, StoryType
from app.repositories.knowledge import KnowledgeRepository
from app.repositories.story import StoryRepository
from app.repositories.transcript import TranscriptRepository
from app.schemas.story import (
    GenerateStoryRequest,
    GenerateStoryResponse,
    RegenerateStoryRequest,
    StoryListResponse,
    StoryQuoteResponse,
    StoryResponse,
    StoryScoreResponse,
    StoryVersionResponse,
)


class StoryService:
    def __init__(
        self,
        story_repo: StoryRepository,
        knowledge_repo: KnowledgeRepository,
        transcript_repo: TranscriptRepository,
        engine: NarrativeEngine | None = None,
    ) -> None:
        self._stories = story_repo
        self._knowledge = knowledge_repo
        self._transcripts = transcript_repo
        self._engine = engine or NarrativeEngine()

    async def generate(self, owner_id: uuid.UUID, payload: GenerateStoryRequest) -> GenerateStoryResponse:
        knowledge = await self._knowledge.get_by_id_for_owner(payload.knowledge_record_id, owner_id)
        if knowledge is None:
            raise NotFoundError("knowledge record not found")
        if knowledge.status != KnowledgeStatus.COMPLETED.value:
            raise ValidationError("knowledge record is not ready for storytelling")

        self._validate_story_types(payload.story_types)
        self._validate_audience(payload.audience)
        if payload.framework_type:
            self._validate_framework(payload.framework_type)

        if payload.background:
            from app.workers.jobs.story import enqueue_story_batch

            items: list[StoryResponse] = []
            for story_type in payload.story_types:
                pending = await self._stories.create_pending(
                    project_id=knowledge.project_id,
                    knowledge_record_id=knowledge.id,
                    story_type=story_type,
                    audience=payload.audience,
                    framework_type=payload.framework_type or "challenge_action_impact",
                )
                items.append(self._to_response(pending))

            enqueue_story_batch(
                str(knowledge.id),
                payload.story_types,
                payload.audience,
                payload.supplemental_text,
                payload.framework_type,
                [str(item.id) for item in items],
            )
            return GenerateStoryResponse(items=items, enqueued=True)

        transcript = await self._get_transcript_content(owner_id, knowledge.transcript_id)
        results: list[StoryResponse] = []
        for story_type in payload.story_types:
            generated = self._engine.generate_story(
                knowledge_record=knowledge,
                story_type=story_type,
                audience=payload.audience,
                transcript=transcript,
                supplemental_text=payload.supplemental_text,
                framework_type=payload.framework_type,
            )
            record = await self._stories.create_pending(
                project_id=knowledge.project_id,
                knowledge_record_id=knowledge.id,
                story_type=story_type,
                audience=payload.audience,
                framework_type=generated.framework_type,
            )
            saved = await self._stories.save_generation(record, generated)
            loaded = await self._stories.get_by_id_for_owner(saved.id, owner_id)
            if loaded is None:
                raise NotFoundError("story not found after save")
            results.append(self._to_response(loaded))
        return GenerateStoryResponse(items=results, enqueued=False)

    async def get_by_id(self, owner_id: uuid.UUID, story_id: uuid.UUID) -> StoryResponse:
        record = await self._stories.get_by_id_for_owner(story_id, owner_id)
        if record is None:
            raise NotFoundError("story not found")
        return self._to_response(record)

    async def list_for_project(self, owner_id: uuid.UUID, project_id: uuid.UUID) -> StoryListResponse:
        items = await self._stories.list_for_project(project_id, owner_id)
        return StoryListResponse(items=[self._to_response(item) for item in items], total=len(items))

    async def regenerate(self, owner_id: uuid.UUID, payload: RegenerateStoryRequest) -> StoryResponse:
        record = await self._stories.get_by_id_for_owner(payload.story_id, owner_id)
        if record is None:
            raise NotFoundError("story not found")

        audience = payload.audience or record.audience
        self._validate_audience(audience)
        if payload.framework_type:
            self._validate_framework(payload.framework_type)

        knowledge = await self._knowledge.get_by_id_for_owner(record.knowledge_record_id, owner_id)
        if knowledge is None:
            raise NotFoundError("knowledge record not found")
        transcript = await self._get_transcript_content(owner_id, knowledge.transcript_id)

        generated = self._engine.generate_story(
            knowledge_record=knowledge,
            story_type=record.story_type,
            audience=audience,
            transcript=transcript,
            framework_type=payload.framework_type or record.framework_type,
        )
        if payload.versions:
            requested = {value.lower() for value in payload.versions}
            generated.versions = [item for item in generated.versions if item.version in requested]
            if not generated.versions:
                raise ValidationError("no versions generated for requested labels")

        record.audience = audience
        record.status = StoryStatus.PROCESSING.value
        await self._stories.update(record)
        saved = await self._stories.save_generation(record, generated)
        loaded = await self._stories.get_by_id_for_owner(saved.id, owner_id)
        if loaded is None:
            raise NotFoundError("story not found after save")
        return self._to_response(loaded)

    async def delete(self, owner_id: uuid.UUID, story_id: uuid.UUID) -> None:
        record = await self._stories.get_by_id_for_owner(story_id, owner_id)
        if record is None:
            raise NotFoundError("story not found")
        await self._stories.delete(record)

    async def _get_transcript_content(self, owner_id: uuid.UUID, transcript_id: uuid.UUID) -> str | None:
        transcript = await self._transcripts.get_by_id_for_owner(transcript_id, owner_id)
        return transcript.content if transcript else None

    @staticmethod
    def _validate_story_types(story_types: list[str]) -> None:
        allowed = {item.value for item in StoryType}
        invalid = set(story_types) - allowed
        if invalid:
            raise ValidationError(f"invalid story_types: {sorted(invalid)}")

    @staticmethod
    def _validate_audience(audience: str) -> None:
        allowed = {item.value for item in StoryAudience}
        if audience not in allowed:
            raise ValidationError(f"invalid audience. allowed: {sorted(allowed)}")

    @staticmethod
    def _validate_framework(framework_type: str) -> None:
        allowed = {item.value for item in StoryFrameworkType}
        if framework_type not in allowed:
            raise ValidationError(f"invalid framework_type. allowed: {sorted(allowed)}")

    @staticmethod
    def _to_response(record: Story) -> StoryResponse:
        versions = record.__dict__.get("versions") or []
        quotes = record.__dict__.get("quotes") or []
        scores = record.__dict__.get("scores") or []
        return StoryResponse(
            id=record.id,
            project_id=record.project_id,
            knowledge_record_id=record.knowledge_record_id,
            story_type=record.story_type,
            audience=record.audience,
            framework_type=record.framework_type,
            status=record.status,
            progress_percent=record.progress_percent,
            error_message=record.error_message,
            arc_beginning=record.arc_beginning,
            arc_conflict=record.arc_conflict,
            arc_challenge=record.arc_challenge,
            arc_action=record.arc_action,
            arc_result=record.arc_result,
            arc_future_direction=record.arc_future_direction,
            versions=[
                StoryVersionResponse(
                    id=item.id,
                    version=item.version,
                    title=item.title,
                    content=item.content,
                    metadata_json=item.metadata_json,
                )
                for item in sorted(versions, key=lambda x: x.version)
            ],
            quotes=[
                StoryQuoteResponse(
                    id=item.id,
                    quote_type=item.quote_type,
                    quote_text=item.quote_text,
                    speaker=item.speaker,
                    rank=item.rank,
                )
                for item in sorted(quotes, key=lambda x: x.rank)
            ],
            scores=[
                StoryScoreResponse(
                    id=item.id,
                    clarity=item.clarity,
                    emotional_strength=item.emotional_strength,
                    narrative_flow=item.narrative_flow,
                    persuasiveness=item.persuasiveness,
                    completeness=item.completeness,
                    overall_score=item.overall_score,
                    analysis_notes=item.analysis_notes,
                )
                for item in scores
            ],
        )
