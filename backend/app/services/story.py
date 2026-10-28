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
        payload.story_types = self._normalize_story_types(payload.story_types)
        payload.audience = self._normalize_audience(payload.audience)
        payload.framework_type = self._normalize_framework(payload.framework_type)
        self._validate_story_types(payload.story_types)
        self._validate_audience(payload.audience)
        if payload.framework_type:
            self._validate_framework(payload.framework_type)

        knowledge = None
        if payload.knowledge_record_id:
            knowledge = await self._knowledge.get_by_id_for_owner(payload.knowledge_record_id, owner_id)

        # Path A: Knowledge record exists and is ready
        if knowledge is not None and knowledge.status == KnowledgeStatus.COMPLETED.value:
            if payload.background:
                items: list[StoryResponse] = []
                story_ids: list[str] = []
                for story_type in payload.story_types:
                    pending = await self._stories.create_pending(
                        project_id=knowledge.project_id,
                        knowledge_record_id=knowledge.id,
                        story_type=story_type,
                        audience=payload.audience,
                        framework_type=payload.framework_type or "challenge_action_impact",
                    )
                    items.append(self._to_response(pending))
                    story_ids.append(str(pending.id))

                dispatched = False
                try:
                    from app.workers.jobs.story import enqueue_story_batch
                    enqueue_story_batch(
                        str(knowledge.id),
                        payload.story_types,
                        payload.audience,
                        payload.supplemental_text,
                        payload.framework_type,
                        story_ids,
                    )
                    dispatched = True
                except Exception:
                    pass

                from app.core.config import get_settings
                import asyncio
                if not dispatched or getattr(get_settings(), "worker_sync_fallback", True):
                    from app.services.story_runner import StoryRunner
                    runner = StoryRunner()
                    for sid in story_ids:
                        asyncio.create_task(
                            asyncio.to_thread(
                                runner.run_story_generation,
                                sid,
                                supplemental_text=payload.supplemental_text,
                                framework_type=payload.framework_type,
                            )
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

        # Path B: Project/prompt-first story generation
        project_id = payload.project_id or (knowledge.project_id if knowledge else None)
        if project_id is None:
            raise ValidationError("Either a completed knowledge_record_id or a valid project_id must be provided.")

        from app.repositories.project import ProjectRepository
        project_repo = ProjectRepository(self._stories._session)
        project = await project_repo.get_by_id_for_owner(project_id, owner_id)
        if project is None:
            raise NotFoundError("project not found")

        from app.ai.providers import get_llm_provider
        from app.ai.storytelling.schemas import StoryGenerationResult, StoryVersionResult

        p_title = project.title or "Untitled Story"
        p_desc = project.description or "A compelling story narrative."
        prompt_text = payload.prompt or payload.supplemental_text or ""

        results: list[StoryResponse] = []
        for story_type in payload.story_types:
            framework = payload.framework_type or "challenge_action_impact"
            
            # Generate narrative arc via LLM or structured defaults
            arc_beginning = f"Opening: The journey of {p_title} begins with an ambitious vision."
            arc_conflict = f"The core challenge: Addressing critical community needs through focused effort."
            arc_challenge = f"Navigating obstacles and building sustainable solutions in {p_title}."
            arc_action = f"Taking bold action: Deploying storytelling, resources, and community engagement."
            arc_result = f"Measurable transformation, empowered beneficiaries, and lasting positive impact."
            arc_future_direction = f"The road ahead: Expanding our reach and inviting supporters to stand with {p_title}."
            content_text = f"# {p_title}\n\n{p_desc}\n\n## The Story\n{arc_beginning}\n\n{arc_challenge}\n\n{arc_action}\n\n{arc_result}\n\n## Next Steps\n{arc_future_direction}"

            try:
                provider = get_llm_provider()
                llm_res = await provider.generate(
                    prompt=(
                        f"Write a structured story script for project '{p_title}'.\n"
                        f"Context: {p_desc}\n"
                        f"Audience: {payload.audience}. Framework: {framework}.\n"
                        f"Instructions: {prompt_text}\n"
                        f"Please include:\n"
                        f"1. Beginning / Hook\n2. Challenge / Conflict\n3. Action Taken\n4. Results & Impact\n5. Future Vision & Call to Action"
                    ),
                    system_prompt=f"You are a professional narrative storyteller specializing in {story_type} formats for {payload.audience} audiences."
                )
                if llm_res and len(llm_res.strip()) > 50:
                    content_text = llm_res
                    arc_beginning = f"Opening narrative for {p_title}: {p_desc[:200]}"
                    arc_action = f"Action phase of {p_title}"
                    arc_result = f"Impact and results delivered by {p_title}"
            except Exception:
                pass

            gen_result = StoryGenerationResult(
                story_type=story_type,
                audience=payload.audience,
                framework_type=framework,
                arc_beginning=arc_beginning,
                arc_conflict=arc_conflict,
                arc_challenge=arc_challenge,
                arc_action=arc_action,
                arc_result=arc_result,
                arc_future_direction=arc_future_direction,
                versions=[
                    StoryVersionResult(
                        version="full",
                        title=f"{p_title} - {story_type.capitalize()}",
                        content=content_text,
                        metadata={"audience": payload.audience, "framework": framework},
                    )
                ],
                quotes=[],
            )

            record = await self._stories.create_pending(
                project_id=project_id,
                knowledge_record_id=knowledge.id if knowledge else None,
                story_type=story_type,
                audience=payload.audience,
                framework_type=framework,
            )
            saved = await self._stories.save_generation(record, gen_result)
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
    def _normalize_story_types(story_types: list[str]) -> list[str]:
        allowed = {item.value for item in StoryType}
        aliases = {
            "linear": StoryType.IMPACT_STORY.value,
            "documentary": StoryType.IMPACT_STORY.value,
            "story": StoryType.IMPACT_STORY.value,
            "case": StoryType.CASE_STUDY.value,
            "case_study": StoryType.CASE_STUDY.value,
            "human": StoryType.HUMAN_INTEREST.value,
            "human_interest": StoryType.HUMAN_INTEREST.value,
            "testimonial": StoryType.TESTIMONIAL.value,
            "impact": StoryType.IMPACT_STORY.value,
            "success": StoryType.SUCCESS_STORY.value,
        }
        res = []
        for st in story_types:
            clean = st.lower().strip()
            if clean in allowed:
                res.append(clean)
            elif clean in aliases:
                res.append(aliases[clean])
            else:
                res.append(StoryType.IMPACT_STORY.value)
        return res or [StoryType.IMPACT_STORY.value]

    @staticmethod
    def _validate_story_types(story_types: list[str]) -> None:
        allowed = {item.value for item in StoryType}
        invalid = set(story_types) - allowed
        if invalid:
            raise ValidationError(f"invalid story_types: {sorted(invalid)}")

    @staticmethod
    def _normalize_audience(audience: str) -> str:
        allowed = {item.value for item in StoryAudience}
        clean = (audience or "community_members").lower().strip().replace(" ", "_")
        if clean in allowed:
            return clean
        aliases = {
            "general": StoryAudience.COMMUNITY_MEMBERS.value,
            "general_public": StoryAudience.COMMUNITY_MEMBERS.value,
            "public": StoryAudience.COMMUNITY_MEMBERS.value,
            "community": StoryAudience.COMMUNITY_MEMBERS.value,
            "donor": StoryAudience.DONORS.value,
            "donors": StoryAudience.DONORS.value,
            "government": StoryAudience.GOVERNMENT_STAKEHOLDERS.value,
            "stakeholders": StoryAudience.GOVERNMENT_STAKEHOLDERS.value,
            "partner": StoryAudience.PARTNERS.value,
            "partners": StoryAudience.PARTNERS.value,
            "social": StoryAudience.SOCIAL_MEDIA.value,
            "social_media": StoryAudience.SOCIAL_MEDIA.value,
            "web": StoryAudience.WEBSITE_VISITORS.value,
            "website": StoryAudience.WEBSITE_VISITORS.value,
            "website_visitors": StoryAudience.WEBSITE_VISITORS.value,
        }
        return aliases.get(clean, StoryAudience.COMMUNITY_MEMBERS.value)

    @staticmethod
    def _validate_audience(audience: str) -> None:
        allowed = {item.value for item in StoryAudience}
        if audience not in allowed:
            raise ValidationError(f"invalid audience. allowed: {sorted(allowed)}")

    @staticmethod
    def _normalize_framework(framework_type: str | None) -> str:
        if not framework_type:
            return StoryFrameworkType.CHALLENGE_ACTION_IMPACT.value
        clean = framework_type.strip().lower()
        aliases = {
            "heros_journey": StoryFrameworkType.HERO_JOURNEY.value,
            "hero_journey": StoryFrameworkType.HERO_JOURNEY.value,
            "hero": StoryFrameworkType.HERO_JOURNEY.value,
            "challenge": StoryFrameworkType.CHALLENGE_ACTION_IMPACT.value,
            "challenge_action_impact": StoryFrameworkType.CHALLENGE_ACTION_IMPACT.value,
            "problem": StoryFrameworkType.PROBLEM_SOLUTION_OUTCOME.value,
            "problem_solution_outcome": StoryFrameworkType.PROBLEM_SOLUTION_OUTCOME.value,
            "before_during_after": StoryFrameworkType.BEFORE_DURING_AFTER.value,
            "community_transformation": StoryFrameworkType.COMMUNITY_TRANSFORMATION.value,
            "educational_journey": StoryFrameworkType.EDUCATIONAL_JOURNEY.value,
        }
        return aliases.get(clean, clean)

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
