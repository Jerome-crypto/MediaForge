"""Podcast application service."""
from __future__ import annotations

import uuid

from app.ai.podcast.engine import PodcastEngine
from app.core.errors import NotFoundError, ValidationError
from app.models.knowledge import KnowledgeStatus
from app.models.podcast import Podcast, PodcastAudience, PodcastFormat, PodcastStatus, PodcastTemplate
from app.repositories.knowledge import KnowledgeRepository
from app.repositories.podcast import PodcastRepository
from app.repositories.story import StoryRepository
from app.repositories.transcript import TranscriptRepository
from app.schemas.podcast import (
    GeneratePodcastRequest,
    GeneratePodcastResponse,
    PodcastChapterResponse,
    PodcastEpisodeResponse,
    PodcastListResponse,
    PodcastResponse,
    PodcastScoreResponse,
    PodcastScriptResponse,
    PodcastShowNotesResponse,
    RegeneratePodcastRequest,
)


class PodcastService:
    def __init__(
        self,
        podcast_repo: PodcastRepository,
        knowledge_repo: KnowledgeRepository,
        transcript_repo: TranscriptRepository,
        story_repo: StoryRepository,
        engine: PodcastEngine | None = None,
    ) -> None:
        self._podcasts = podcast_repo
        self._knowledge = knowledge_repo
        self._transcripts = transcript_repo
        self._stories = story_repo
        self._engine = engine or PodcastEngine()

    async def generate(
        self, owner_id: uuid.UUID, payload: GeneratePodcastRequest
    ) -> GeneratePodcastResponse:
        knowledge = None
        project_id: uuid.UUID | None = payload.project_id

        # Resolve knowledge record if provided
        if payload.knowledge_record_id:
            knowledge = await self._knowledge.get_by_id_for_owner(payload.knowledge_record_id, owner_id)
            if knowledge is None:
                raise NotFoundError("knowledge record not found")
            if knowledge.status != KnowledgeStatus.COMPLETED.value:
                raise ValidationError("knowledge record is not ready for podcast generation")
            project_id = project_id or knowledge.project_id

        # If no knowledge record, fall back to project-first generation
        if knowledge is None and project_id is None:
            raise ValidationError(
                "Either a completed knowledge_record_id or a valid project_id must be provided."
            )

        # Resolve project_id from knowledge if not explicitly supplied
        if knowledge is not None and project_id is None:
            project_id = knowledge.project_id

        self._validate_format(payload.podcast_format)
        self._validate_audience(payload.audience)
        self._validate_template(payload.template_type)

        story = None
        if payload.story_id:
            story = await self._stories.get_by_id_for_owner(payload.story_id, owner_id)
            if story is None:
                raise NotFoundError("story not found")

        # Build supplemental text from project context if no knowledge record
        supplemental_text = payload.supplemental_text
        if knowledge is None:
            from app.repositories.project import ProjectRepository
            project_repo = ProjectRepository(self._podcasts._session)
            project = await project_repo.get_by_id_for_owner(project_id, owner_id)
            if project is None:
                raise NotFoundError("project not found")
            extra = f"Project: {project.title}\n{project.description or ''}"
            supplemental_text = f"{supplemental_text}\n{extra}" if supplemental_text else extra

        if payload.background:
            pending = await self._podcasts.create_pending(
                project_id=project_id,
                knowledge_record_id=knowledge.id if knowledge else None,
                podcast_format=payload.podcast_format,
                audience=payload.audience,
                template_type=payload.template_type,
                story_id=payload.story_id,
            )
            dispatched = False
            try:
                from app.workers.jobs.podcast import enqueue_podcast_generation
                enqueue_podcast_generation(str(pending.id), supplemental_text)
                dispatched = True
            except Exception:
                pass

            from app.core.config import get_settings
            if not dispatched or getattr(get_settings(), "worker_sync_fallback", True):
                from app.services.podcast_runner import PodcastRunner
                import asyncio
                asyncio.create_task(
                    asyncio.to_thread(
                        PodcastRunner().run_generation,
                        str(pending.id),
                        supplemental_text=supplemental_text,
                    )
                )
            return GeneratePodcastResponse(items=[self._to_response(pending)], enqueued=True)

        transcript = None
        if knowledge and knowledge.transcript_id:
            transcript = await self._get_transcript_content(owner_id, knowledge.transcript_id)
        generated = self._engine.generate_episode(
            knowledge_record=knowledge,
            podcast_format=payload.podcast_format,
            audience=payload.audience,
            template_type=payload.template_type,
            transcript=transcript,
            supplemental_text=supplemental_text,
            story=story,
        )
        record = await self._podcasts.create_pending(
            project_id=project_id,
            knowledge_record_id=knowledge.id if knowledge else None,
            podcast_format=payload.podcast_format,
            audience=payload.audience,
            template_type=payload.template_type,
            story_id=payload.story_id,
        )
        saved = await self._podcasts.save_generation(record, generated)
        loaded = await self._podcasts.get_by_id_for_owner(saved.id, owner_id)
        if loaded is None:
            raise NotFoundError("podcast not found after save")
        return GeneratePodcastResponse(items=[self._to_response(loaded)], enqueued=False)

    async def get_by_id(self, owner_id: uuid.UUID, podcast_id: uuid.UUID) -> PodcastResponse:
        record = await self._podcasts.get_by_id_for_owner(podcast_id, owner_id)
        if record is None:
            raise NotFoundError("podcast not found")
        return self._to_response(record)

    async def list_for_project(self, owner_id: uuid.UUID, project_id: uuid.UUID) -> PodcastListResponse:
        items = await self._podcasts.list_for_project(project_id, owner_id)
        return PodcastListResponse(items=[self._to_response(item) for item in items], total=len(items))

    async def regenerate(self, owner_id: uuid.UUID, payload: RegeneratePodcastRequest) -> PodcastResponse:
        record = await self._podcasts.get_by_id_for_owner(payload.podcast_id, owner_id)
        if record is None:
            raise NotFoundError("podcast not found")

        audience = payload.audience or record.audience
        podcast_format = payload.podcast_format or record.podcast_format
        template_type = payload.template_type or record.template_type
        self._validate_format(podcast_format)
        self._validate_audience(audience)
        self._validate_template(template_type)

        knowledge = await self._knowledge.get_by_id_for_owner(record.knowledge_record_id, owner_id)
        if knowledge is None:
            raise NotFoundError("knowledge record not found")
        transcript = await self._get_transcript_content(owner_id, knowledge.transcript_id)
        story = None
        if record.story_id:
            story = await self._stories.get_by_id_for_owner(record.story_id, owner_id)

        generated = self._engine.generate_episode(
            knowledge_record=knowledge,
            podcast_format=podcast_format,
            audience=audience,
            template_type=template_type,
            transcript=transcript,
            story=story,
        )
        record.audience = audience
        record.podcast_format = podcast_format
        record.template_type = template_type
        record.status = PodcastStatus.PROCESSING.value
        await self._podcasts.update(record)
        saved = await self._podcasts.save_generation(record, generated)
        loaded = await self._podcasts.get_by_id_for_owner(saved.id, owner_id)
        if loaded is None:
            raise NotFoundError("podcast not found after save")
        return self._to_response(loaded)

    async def delete(self, owner_id: uuid.UUID, podcast_id: uuid.UUID) -> None:
        record = await self._podcasts.get_by_id_for_owner(podcast_id, owner_id)
        if record is None:
            raise NotFoundError("podcast not found")
        await self._podcasts.delete(record)

    async def _get_transcript_content(self, owner_id: uuid.UUID, transcript_id: uuid.UUID) -> str | None:
        transcript = await self._transcripts.get_by_id_for_owner(transcript_id, owner_id)
        return transcript.content if transcript else None

    @staticmethod
    def _validate_format(podcast_format: str) -> None:
        allowed = {item.value for item in PodcastFormat}
        if podcast_format not in allowed:
            raise ValidationError(f"invalid podcast_format. allowed: {sorted(allowed)}")

    @staticmethod
    def _validate_audience(audience: str) -> None:
        allowed = {item.value for item in PodcastAudience}
        if audience not in allowed:
            raise ValidationError(f"invalid audience. allowed: {sorted(allowed)}")

    @staticmethod
    def _validate_template(template_type: str) -> None:
        allowed = {item.value for item in PodcastTemplate}
        if template_type not in allowed:
            raise ValidationError(f"invalid template_type. allowed: {sorted(allowed)}")

    @staticmethod
    def _to_response(record: Podcast) -> PodcastResponse:
        episode = record.__dict__.get("episode")
        scripts = record.__dict__.get("scripts") or []
        chapters = record.__dict__.get("chapters") or []
        show_notes = record.__dict__.get("show_notes") or []
        scores = record.__dict__.get("scores") or []
        return PodcastResponse(
            id=record.id,
            project_id=record.project_id,
            knowledge_record_id=record.knowledge_record_id,
            story_id=record.story_id,
            podcast_format=record.podcast_format,
            audience=record.audience,
            template_type=record.template_type,
            status=record.status,
            progress_percent=record.progress_percent,
            error_message=record.error_message,
            episode=(
                PodcastEpisodeResponse(
                    id=episode.id,
                    working_title=episode.working_title,
                    title_options_json=episode.title_options_json,
                    descriptions_json=episode.descriptions_json,
                    key_takeaways_json=episode.key_takeaways_json,
                    outline_json=episode.outline_json,
                    interview_questions_json=episode.interview_questions_json,
                )
                if episode
                else None
            ),
            scripts=[
                PodcastScriptResponse(
                    id=item.id,
                    script_type=item.script_type,
                    content=item.content,
                    metadata_json=item.metadata_json,
                )
                for item in scripts
            ],
            chapters=[
                PodcastChapterResponse(
                    id=item.id,
                    timestamp_label=item.timestamp_label,
                    title=item.title,
                    description=item.description,
                    rank=item.rank,
                )
                for item in sorted(chapters, key=lambda x: x.rank)
            ],
            show_notes=[
                PodcastShowNotesResponse(
                    id=item.id,
                    content=item.content,
                    metadata_json=item.metadata_json,
                )
                for item in show_notes
            ],
            scores=[
                PodcastScoreResponse(
                    id=item.id,
                    structure=item.structure,
                    clarity=item.clarity,
                    engagement=item.engagement,
                    flow=item.flow,
                    audience_fit=item.audience_fit,
                    overall_score=item.overall_score,
                    analysis_notes=item.analysis_notes,
                )
                for item in scores
            ],
        )
