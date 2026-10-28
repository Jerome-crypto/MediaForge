"""Content studio application service."""
from __future__ import annotations

import json
import uuid

from app.ai.content_studio.engine import ContentGenerationEngine
from app.ai.content_studio.exports.service import ContentExportService, ExportFormat
from app.ai.content_studio.schemas import VersionResult
from app.core.errors import NotFoundError, ValidationError
from app.models.generated_content import ContentTone, GeneratedContent, GenerationStatus, StudioContentType
from app.models.knowledge import KnowledgeStatus
from app.repositories.generated_content import GeneratedContentRepository
from app.repositories.knowledge import KnowledgeRepository
from app.repositories.transcript import TranscriptRepository
from app.schemas.generated_content import (
    ContentVersionResponse,
    GenerateContentRequest,
    GenerateContentResponse,
    GeneratedContentListResponse,
    GeneratedContentResponse,
    RegenerateContentRequest,
)


class GeneratedContentService:
    def __init__(
        self,
        content_repo: GeneratedContentRepository,
        knowledge_repo: KnowledgeRepository,
        transcript_repo: TranscriptRepository,
        engine: ContentGenerationEngine | None = None,
        exporter: ContentExportService | None = None,
    ) -> None:
        self._content = content_repo
        self._knowledge = knowledge_repo
        self._transcripts = transcript_repo
        self._engine = engine or ContentGenerationEngine()
        self._exporter = exporter or ContentExportService()

    async def generate(
        self,
        owner_id: uuid.UUID,
        payload: GenerateContentRequest,
    ) -> GenerateContentResponse:
        content_types = list(payload.content_types or [])
        if payload.content_type and payload.content_type not in content_types:
            content_types.append(payload.content_type)
        if not content_types:
            content_types = ["social"]

        self._validate_content_types(content_types)
        self._validate_tone(payload.tone)

        record = None
        if payload.knowledge_record_id is not None:
            record = await self._knowledge.get_by_id_for_owner(
                payload.knowledge_record_id, owner_id
            )

        # Path A: Knowledge record is ready -> use knowledge generation engine
        if record is not None and record.status == KnowledgeStatus.COMPLETED.value:
            if payload.background and len(content_types) > 0:
                from app.workers.jobs.content import enqueue_batch_generation

                items = []
                for content_type in content_types:
                    pending = await self._content.create_pending(
                        project_id=record.project_id,
                        knowledge_record_id=record.id,
                        content_type=content_type,
                        tone=payload.tone,
                    )
                    items.append(self._to_response(pending))

                enqueue_batch_generation(
                    str(record.id),
                    content_types,
                    payload.tone,
                    [str(item.id) for item in items],
                )
                return GenerateContentResponse(items=items, enqueued=True)

            results = []
            transcript = await self._get_transcript_content(owner_id, record.transcript_id)
            for content_type in content_types:
                gen_result = self._engine.generate(
                    record, content_type, payload.tone, transcript=transcript
                )
                saved = await self._content.create_pending(
                    project_id=record.project_id,
                    knowledge_record_id=record.id,
                    content_type=content_type,
                    tone=payload.tone,
                )
                saved = await self._content.save_generation(saved, gen_result)
                loaded = await self._content.get_by_id_for_owner(saved.id, owner_id)
                if loaded is None:
                    raise NotFoundError("generated content not found after save")
                results.append(self._to_response(loaded))
            return GenerateContentResponse(items=results, enqueued=False)

        # Path B: Prompt/Project-first generation (no completed knowledge record)
        project_id = payload.project_id or (record.project_id if record else None)
        if project_id is None:
            raise ValidationError("Either a completed knowledge_record_id or a valid project_id must be provided.")

        results = []
        for content_type in content_types:
            saved = await self.generate_from_project_context(
                owner_id=owner_id,
                project_id=project_id,
                content_type=content_type,
                tone=payload.tone,
                prompt_override=payload.prompt or "",
                knowledge_record_id=record.id if record else None,
            )
            loaded = await self._content.get_by_id_for_owner(saved.id, owner_id)
            if loaded is None:
                raise NotFoundError("generated content not found after save")
            results.append(self._to_response(loaded))

        return GenerateContentResponse(items=results, enqueued=False)

    async def generate_from_project_context(
        self,
        owner_id: uuid.UUID,
        project_id: uuid.UUID,
        content_type: str,
        tone: str = "professional",
        prompt_override: str = "",
        knowledge_record_id: uuid.UUID | None = None,
    ) -> GeneratedContent:
        from app.ai.content_studio.schemas import GenerationResult, VersionResult
        from app.ai.providers import get_llm_provider
        from app.core.config import reload_settings
        from app.repositories.project import ProjectRepository

        reload_settings()
        project_repo = ProjectRepository(self._content._session)
        project = await project_repo.get_by_id_for_owner(project_id, owner_id)
        if project is None:
            raise NotFoundError("project not found")

        # Parse structured metadata from prompt string if present (e.g. from wizard)
        _meta: dict[str, str] = {}
        for segment in (prompt_override or "").split("|"):
            if ":" in segment:
                key, _, val = segment.partition(":")
                _meta[key.strip().lower().replace(" ", "_")] = val.strip()

        p_goal = _meta.get("goal", "")
        p_audience = _meta.get("target_audience", "")
        p_style = _meta.get("style", "")
        p_voice = _meta.get("voice", "")
        p_type = _meta.get("type", content_type)

        base_context = f"Project: {project.title}\nDescription: {project.description or 'A MediaForge production project'}\n"
        if p_goal:
            base_context += f"Goal: {p_goal}\n"
        if p_audience:
            base_context += f"Target Audience: {p_audience}\n"
        if p_style:
            base_context += f"Content Style: {p_style}\n"
        if p_voice:
            base_context += f"Voice/Tone: {p_voice}\n"

        # Inject Brand Persona from Brand Studio
        try:
            from app.services.brand_service import BrandService
            brand_svc = BrandService(self._content._session)
            brand = await brand_svc.get_or_create_default(owner_id)
            if brand:
                base_context += (
                    f"Brand Name: {brand.name}\n"
                    f"Brand Voice: {brand.tone_of_voice}\n"
                )
                if brand.tagline:
                    base_context += f"Brand Tagline: {brand.tagline}\n"
                if brand.hashtags:
                    base_context += f"Brand Hashtags: {brand.hashtags}\n"
                if brand.guidelines:
                    base_context += f"Brand Style Guidelines: {brand.guidelines}\n"
        except Exception:
            pass

        PROMPTS: dict[str, str] = {
            "social": f"{base_context}\nWrite 3 highly engaging, platform-specific social media posts (LinkedIn, X/Twitter, Instagram/Facebook) tailored for this project.\nMake them authentic, include relevant hashtags and a strong call-to-action.\n{prompt_override}",
            "blog": f"{base_context}\nWrite a compelling 700-900 word blog article about this project.\nInclude: catchy headline, engaging intro, 3-4 key sections with subheadings, real impact, and conclusion with CTA.\n{prompt_override}",
            "transcript": f"{base_context}\nWrite a natural-sounding narration transcript for a 3-5 minute video/podcast.\nInclude timestamps, narrative arc, and a memorable closing line.\n{prompt_override}",
            "podcast": f"{base_context}\nWrite a complete podcast episode script.\nInclude: intro music cue, host greeting, background segment, core discussion, listener engagement question, outro.\n{prompt_override}",
            "story": f"{base_context}\nWrite a compelling story-driven narrative.\nStructure: Hook -> Background -> Challenge -> Solution -> Impact -> Call-to-action.\n{prompt_override}",
            "linkedin": f"{base_context}\nWrite a high-performing LinkedIn post.\nStart with a scroll-stopping hook, value proposition, 3-4 bullet insights, and discussion prompt.\n{prompt_override}",
            "documentary": f"{base_context}\nWrite a full documentary script narration.\nInclude scene descriptions, narrator lines, interview cue prompts, and closing statement.\n{prompt_override}",
            "highlights": f"{base_context}\nWrite a highlights reel script and social post package.\nInclude event summary, 3 key moments, video caption, and short-form social posts.\n{prompt_override}",
        }

        system_prompt = PROMPTS.get(content_type, PROMPTS.get("social", ""))
        result_text = ""

        try:
            provider = get_llm_provider()
            result_text = await provider.generate(
                prompt=system_prompt,
                system_prompt=(
                    f"You are a professional content creator, media strategist, and copywriter specializing in {p_type or content_type}. "
                    f"Audience: {p_audience or 'general'}. Style: {p_style or tone}."
                ),
            )
        except Exception:
            p_title = project.title or "Untitled Media Production"
            p_desc = project.description or "A powerful storytelling and media production project."
            clean_tag = p_title.replace(" ", "")
            aud_line = f" for {p_audience}" if p_audience else ""
            goal_line = f"\nOur goal: {p_goal}." if p_goal else ""
            style_line = (p_style or tone).capitalize()

            if content_type in ("social", "facebook_post", "x_post", "instagram_caption"):
                result_text = f"""📱 **SOCIAL MEDIA CAMPAIGN: {p_title}**{aud_line.upper()}
{goal_line}

1️⃣ **LinkedIn / Professional:**
🚀 Excited to share **{p_title}** with the world!

{p_desc}

Key takeaways:
• {style_line} storytelling that drives real audience engagement
• Multi-format content: podcasts, video reels, articles — all from one source
• Measurable impact delivered to your audience efficiently

What's your biggest challenge in content distribution? Share below 👇
#{clean_tag} #ContentStrategy #MediaForge #Storytelling

---

2️⃣ **X / Twitter Thread:**
🧵 1/3: {p_title} — {p_desc[:120]}...

2/3: Whether reaching {p_audience or "your audience"} through podcasts, short clips, or articles — consistent narrative is key to growth.{goal_line}

3/3: Explore the full project and follow our journey! #{clean_tag} #MediaForge #{style_line.replace(' ', '')}

---

3️⃣ **Instagram / Facebook:**
✨ From raw footage to ready-to-publish content — **{p_title}** is live!
{goal_line}
Drop a 🔥 if you want a behind-the-scenes breakdown.
Link in bio 🔗 #{clean_tag} #BehindTheScenes #ContentCreation"""
            elif content_type in ("blog", "blog_article"):
                result_text = f"""# {p_title}: {style_line} Storytelling That Makes an Impact{aud_line.capitalize()}

**Published by MediaForge Studio**
{goal_line}

## Overview
{p_desc}

In today's content-saturated landscape, creating meaningful, multi-format content that genuinely resonates with {p_audience or "your audience"} requires both strategy and craft.

## Why This Matters
This project was built with a clear purpose: {p_goal or "to inform, inspire, and drive action"} through high-quality media production.

## Key Highlights
- **Storytelling Approach**: {style_line} narrative crafted for authentic engagement.
- **Audience Focus**: Tailored specifically for {p_audience or "a diverse, growth-minded audience"}.
- **Production Quality**: Studio-grade voice narration, precision video editing, structured transcripts.
- **Multi-Platform Reach**: Distributed across podcast, social, and written formats simultaneously.

## Impact & Results
As **{p_title}** continues to grow, every piece of content serves the core mission: {p_goal or "delivering value and sparking conversation"}.

## Looking Ahead
Stay tuned for upcoming releases, behind-the-scenes content, and our full documentary.

*Join the conversation on social media using #{clean_tag}.*"""
            elif content_type == "podcast":
                result_text = f"""🎙️ **PODCAST EPISODE SCRIPT: {p_title}**{aud_line.upper()}
{goal_line}

**[INTRO MUSIC CUE — {style_line}, Modern, 8 seconds]**

**Host**: "Welcome back! You're listening to the MediaForge Podcast. I'm your host, and today we're going deep on **{p_title}**."

**Host**: "{p_desc}{'  Our goal for this episode: ' + p_goal + '.' if p_goal else ''} Let's get into it."

**[01:30 — BACKGROUND SEGMENT]**
**Host**: "Before we dive in — who is this really for? {p_audience or 'Creators and storytellers everywhere.'}. And why does that matter? Because {p_goal or 'the right story told the right way changes everything'}."

**[03:00 — CORE INSIGHTS]**
**Narrator/Guest**: "Three things that stand out about {p_title}:
1. It's built {style_line.lower()} from the ground up.
2. Every format — video, podcast, article — is designed to work together.
3. The audience ({p_audience or 'your listeners'}) will feel heard and engaged."

**[05:30 — LISTENER QUESTION]**
**Host**: "Here's what I want you to think about: What story are YOU sitting on that the world needs to hear? DM us — we read every message."

**[06:00 — OUTRO]**
**Host**: "That's a wrap on today's episode! Subscribe, leave a review, and share with one person who needs to hear this. Until next time — keep creating!" 🎙️"""
            elif content_type == "transcript":
                result_text = f"""📄 **NARRATION TRANSCRIPT: {p_title}**
{goal_line}

[00:00.00] **Narrator**: Welcome. Today, we bring you the story of {p_title}.
[00:06.50] **Narrator**: {p_desc[:200]}{'...' if len(p_desc) > 200 else ''}
[00:18.00] **Narrator**: {f'Our goal: {p_goal}.' if p_goal else 'This project was built with intention and precision.'}
[00:28.00] **Narrator**: {f'We speak directly to {p_audience}.' if p_audience else 'Through every frame and every word, we prioritize authenticity.'}
[00:42.00] **Narrator**: From field recordings to studio narrations — every detail is crafted for clarity and emotional resonance.
[01:02.00] **Narrator**: The {style_line.lower()} approach here is deliberate: to move, inform, and inspire.
[01:20.00] **Narrator**: Thank you for being part of this story. Follow our journey — #{clean_tag}."""
            elif content_type in ("linkedin", "linkedin_post"):
                result_text = f"""💼 **LINKEDIN POST: {p_title}**

I've been working on something that genuinely excites me. 💡{goal_line}

**{p_title}** is about more than just content — it's about creating {style_line.lower()} narratives that actually connect with {p_audience or 'the right people'}.

Here are 3 principles that guided our approach:
1. **Audience first** — Every decision starts with: what does {p_audience or 'our audience'} actually need?
2. **Repurpose with purpose** — One recording becomes a podcast, social posts, and a blog article.
3. **{style_line} voice, always** — High-quality narration builds trust before the first word is finished.

{p_desc[:200]}

If you're building for {p_audience or 'a purpose-driven community'}, I'd love to connect and hear how you're approaching this. Drop your thoughts below! 👇

#{clean_tag} #MediaForge #ContentStrategy #Leadership #DigitalMedia"""
            else:
                result_text = f"""🎬 **STORY NARRATIVE: {p_title}**

**Hook**: Every great movement begins with a story worth telling.
**Background**: {p_desc}
**Challenge**: Bridging the gap between raw field media and polished, ready-to-publish content.
**Solution**: MediaForge automated pipelines turn audio notes, video clips, and documents into a synchronized media library.
**Impact**: High-engagement podcasts, vertical reels, and articles delivered to your audience in minutes.
**Call to Action**: Explore the full story at #{clean_tag}!"""

        pending = await self._content.create_pending(
            project_id=project_id,
            knowledge_record_id=knowledge_record_id,
            content_type=content_type,
            tone=tone,
        )

        gen_result = GenerationResult(
            content_type=content_type,
            tone=tone,
            versions=[
                VersionResult(
                    version="full",
                    title=f"{project.title} - {content_type.capitalize()}",
                    content=result_text,
                    metadata={"word_count": len(result_text.split()), "content_type": content_type},
                )
            ],
        )

        return await self._content.save_generation(pending, gen_result)

    async def get_by_id(
        self, owner_id: uuid.UUID, content_id: uuid.UUID
    ) -> GeneratedContentResponse:
        record = await self._content.get_by_id_for_owner(content_id, owner_id)
        if record is None:
            raise NotFoundError("generated content not found")
        return self._to_response(record)

    async def list_for_project(
        self, owner_id: uuid.UUID, project_id: uuid.UUID
    ) -> GeneratedContentListResponse:
        items = await self._content.list_for_project(project_id, owner_id)
        return GeneratedContentListResponse(
            items=[self._to_response(r) for r in items],
            total=len(items),
        )

    async def regenerate(
        self,
        owner_id: uuid.UUID,
        content_id: uuid.UUID,
        payload: RegenerateContentRequest,
    ) -> GeneratedContentResponse:
        record = await self._content.get_by_id_for_owner(content_id, owner_id)
        if record is None:
            raise NotFoundError("generated content not found")

        tone = payload.tone or record.tone or "professional"
        if tone not in {t.value for t in ContentTone}:
            tone = "professional"

        knowledge = None
        if record.knowledge_record_id is not None:
            knowledge = await self._knowledge.get_by_id_for_owner(
                record.knowledge_record_id, owner_id
            )

        gen_result = None
        if knowledge is not None:
            transcript = await self._get_transcript_content(owner_id, knowledge.transcript_id)
            try:
                gen_result = self._engine.generate(
                    knowledge, record.content_type, tone, transcript=transcript
                )
                if payload.versions:
                    allowed = {v.lower() for v in payload.versions}
                    gen_result.versions = [v for v in gen_result.versions if v.version in allowed]
                    if not gen_result.versions:
                        raise ValidationError("no versions generated for requested labels")
            except Exception:
                gen_result = None

        if gen_result is None:
            # Direct project-based content regeneration
            from app.ai.content_studio.schemas import GenerationResult, VersionResult
            from app.ai.providers import get_llm_provider
            from app.core.config import reload_settings
            from app.repositories.project import ProjectRepository

            reload_settings()
            project_repo = ProjectRepository(self._content._session)
            project = await project_repo.get_by_id_for_owner(record.project_id, owner_id)
            p_title = project.title if project else "MediaForge Project"
            p_desc = (project.description if project else "") or "A MediaForge production"

            prompt_override = payload.prompt_override or ""
            sys_prompt = (
                f"You are a professional content creator and copywriter specializing in {record.content_type} content. "
                f"Tone: {tone}."
            )
            user_prompt = (
                f"Regenerate fresh, engaging, and high-impact {record.content_type} content for project: '{p_title}'.\n"
                f"Project Context: {p_desc}\n"
                f"Requested Tone: {tone}\n"
                f"Additional Instructions/Customizations: {prompt_override}\n\n"
                f"Make this version distinct, well-structured, and production-ready."
            )

            try:
                provider = get_llm_provider()
                result_text = await provider.generate(prompt=user_prompt, system_prompt=sys_prompt)
            except Exception:
                result_text = (
                    f"✨ **REGENERATED {record.content_type.upper()}: {p_title}**\n\n"
                    f"{p_desc}\n\n"
                    f"• Tone: {tone.capitalize()}\n"
                    f"• Updated Version: Fresh narrative structure with focused messaging.\n"
                    f"{f'• Custom Request: {prompt_override}' if prompt_override else ''}"
                )

            gen_result = GenerationResult(
                content_type=record.content_type,
                tone=tone,
                versions=[
                    VersionResult(
                        version="full",
                        title=f"{p_title} - {record.content_type.capitalize()} (Regenerated)",
                        content=result_text,
                        metadata={"word_count": len(result_text.split()), "content_type": record.content_type},
                    )
                ],
            )

        record.tone = tone
        record.status = GenerationStatus.PROCESSING.value
        await self._content.update(record)
        saved = await self._content.save_generation(record, gen_result)
        loaded = await self._content.get_by_id_for_owner(saved.id, owner_id)
        if loaded is None:
            raise NotFoundError("generated content not found after save")
        return self._to_response(loaded)

    async def delete(self, owner_id: uuid.UUID, content_id: uuid.UUID) -> None:
        record = await self._content.get_by_id_for_owner(content_id, owner_id)
        if record is None:
            raise NotFoundError("generated content not found")
        await self._content.delete(record)

    async def export(
        self,
        owner_id: uuid.UUID,
        content_id: uuid.UUID,
        export_format: ExportFormat,
    ) -> tuple[bytes, str, str]:
        record = await self._content.get_by_id_for_owner(content_id, owner_id)
        if record is None:
            raise NotFoundError("generated content not found")
        if record.status != GenerationStatus.COMPLETED.value:
            raise ValidationError("content is not ready for export")
        return self._exporter.export(record, export_format=export_format)

    async def _get_transcript_content(
        self, owner_id: uuid.UUID, transcript_id: uuid.UUID
    ) -> str | None:
        transcript = await self._transcripts.get_by_id_for_owner(transcript_id, owner_id)
        return transcript.content if transcript else None

    @staticmethod
    def _validate_content_types(content_types: list[str]) -> None:
        valid = {t.value for t in StudioContentType} | {
            "social", "blog", "transcript", "podcast", "story", "linkedin",
            "documentary", "highlights", "marketing", "news", "education",
            "key_takeaways", "case_study", "newsletter", "press_release"
        }
        invalid = set(content_types) - valid
        if invalid:
            raise ValidationError(f"invalid content_types: {sorted(invalid)}")

    @staticmethod
    def _validate_tone(tone: str) -> None:
        valid = {t.value for t in ContentTone}
        if tone not in valid:
            raise ValidationError(f"invalid tone. allowed: {sorted(valid)}")

    @staticmethod
    def _to_response(record: GeneratedContent) -> GeneratedContentResponse:
        versions = record.__dict__.get("versions") or []
        return GeneratedContentResponse(
            id=record.id,
            project_id=record.project_id,
            knowledge_record_id=record.knowledge_record_id,
            content_type=record.content_type,
            tone=record.tone,
            status=record.status,
            progress_percent=record.progress_percent,
            error_message=record.error_message,
            versions=[
                ContentVersionResponse(
                    id=v.id,
                    version=v.version,
                    title=v.title,
                    content=v.content,
                    metadata_json=v.metadata_json,
                )
                for v in sorted(versions, key=lambda x: x.version)
            ],
        )
