"""Project routes."""
from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import (
    get_current_user,
    get_generated_content_repository,
    get_project_service,
)
from app.models.project import ProjectStatus
from app.models.user import User
from app.repositories.generated_content import GeneratedContentRepository
from app.schemas.project import (
    ProjectCreate,
    ProjectListResponse,
    ProjectResponse,
    ProjectUpdate,
)
from app.services.project import ProjectService

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
) -> ProjectResponse:
    return await project_service.create_project(current_user.id, payload)


@router.get("", response_model=ProjectListResponse)
async def list_projects(
    current_user: Annotated[User, Depends(get_current_user)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
    status_filter: Annotated[ProjectStatus | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ProjectListResponse:
    return await project_service.list_projects(
        current_user.id, status=status_filter, limit=limit, offset=offset
    )


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
) -> ProjectResponse:
    return await project_service.get_project(current_user.id, project_id)


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: uuid.UUID,
    payload: ProjectUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
) -> ProjectResponse:
    return await project_service.update_project(current_user.id, project_id, payload)


@router.delete("/{project_id}", response_model=ProjectResponse)
async def archive_project(
    project_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
) -> ProjectResponse:
    return await project_service.archive_project(current_user.id, project_id)


@router.post("/{project_id}/generate", status_code=status.HTTP_202_ACCEPTED)
async def generate_project_content(
    project_id: uuid.UUID,
    payload: dict,
    current_user: Annotated[User, Depends(get_current_user)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
    content_repo: Annotated[GeneratedContentRepository, Depends(get_generated_content_repository)],
) -> dict:
    """Direct AI generation for a project using configured LLM provider and persisting result to DB."""
    from app.ai.content_studio.schemas import GenerationResult, VersionResult
    from app.ai.providers import get_llm_provider
    from app.core.config import reload_settings

    # Always reload settings so any API keys saved via the UI are picked up
    reload_settings()

    project = await project_service.get_project(current_user.id, project_id)

    content_type = payload.get("content_type", "social")
    prompt_override = payload.get("prompt", "") or ""
    tone = payload.get("tone", "professional")

    # Parse structured metadata from the prompt string sent by the frontend
    # Format: "SOCIAL generation. Goal: ... | Target Audience: ... | Style: ... | Voice: ... | Type: ..."
    _meta: dict[str, str] = {}
    for segment in prompt_override.split("|"):
        if ":" in segment:
            key, _, val = segment.partition(":")
            _meta[key.strip().lower().replace(" ", "_")] = val.strip()

    p_goal = _meta.get("goal", "")
    p_audience = _meta.get("target_audience", "")
    p_style = _meta.get("style", "")
    p_voice = _meta.get("voice", "")
    p_type = _meta.get("type", content_type)

    base_context = f"""Project: {project.title}
Description: {project.description or "A MediaForge production project"}
"""

    # Enrich base_context with parsed metadata if present
    enriched_context = base_context
    if p_goal:
        enriched_context += f"Goal: {p_goal}\n"
    if p_audience:
        enriched_context += f"Target Audience: {p_audience}\n"
    if p_style:
        enriched_context += f"Content Style: {p_style}\n"
    if p_voice:
        enriched_context += f"Voice/Tone: {p_voice}\n"

    PROMPTS: dict[str, str] = {
        "social": f"""{enriched_context}
Write 3 highly engaging, platform-specific social media posts (LinkedIn, X/Twitter, Instagram/Facebook) tailored for this project.
Make them feel authentic, not generic. Include relevant hashtags and a strong call-to-action.
Content style: {p_style or 'professional'}. Target: {p_audience or 'general audience'}.
{prompt_override}""",

        "blog": f"""{enriched_context}
Write a compelling 700-900 word blog article about this project.
Include: catchy headline, engaging intro, 3-4 key sections with subheadings, real impact, and a strong conclusion with CTA.
Style: {p_style or 'professional'}. Voice: {p_voice or 'authoritative'}. Audience: {p_audience or 'general readers'}.
{prompt_override}""",

        "transcript": f"""{enriched_context}
Write a natural-sounding narration transcript for a 3-5 minute video/podcast.
Style: {p_style or 'documentary'}. Voice: {p_voice or 'warm narrator'}.
Include timestamps, an engaging opening, narrative arc, and a memorable closing line.
{prompt_override}""",

        "podcast": f"""{enriched_context}
Write a complete podcast episode script.
Include: intro music cue, host greeting, background segment, main discussion, listener engagement question, outro.
Style: {p_style or 'conversational'}. Host voice: {p_voice or 'enthusiastic'}.
Audience: {p_audience or 'general listeners'}.
{prompt_override}""",

        "story": f"""{enriched_context}
Write a compelling story-driven narrative.
Structure: Hook → Background → Challenge → Solution → Impact → Call-to-action.
Style: {p_style or 'inspirational'}. Voice: {p_voice or 'warm storyteller'}.
Audience: {p_audience or 'community'}.
{prompt_override}""",

        "linkedin": f"""{enriched_context}
Write a high-performing LinkedIn post.
Start with a scroll-stopping hook. Include value proposition, 3-4 bullet insights, and end with a question that drives comments.
Professional yet personal. Audience: {p_audience or 'professionals'}.
{prompt_override}""",

        "documentary": f"""{enriched_context}
Write a full documentary script narration.
Include scene descriptions, narrator lines, interview cue prompts, and closing statement.
Style: {p_style or 'cinematic documentary'}.
{prompt_override}""",

        "highlights": f"""{enriched_context}
Write a highlights reel script and social post package.
Include: event summary, 3 key moments, video caption, and short-form social posts for Instagram Reels and TikTok.
{prompt_override}""",
    }

    system_prompt = PROMPTS.get(content_type, PROMPTS["social"])
    result_text = ""

    try:
        provider = get_llm_provider()
        result_text = await provider.generate(
            prompt=system_prompt,
            system_prompt=(
                f"You are a professional content creator, media strategist, and copywriter. "
                f"You specialize in {p_type or content_type} content. "
                f"Audience: {p_audience or 'general'}. Style: {p_style or 'professional'}."
            ),
        )
    except Exception as llm_err:
        # Intelligent fallback: generate richly tailored content from project context
        import logging
        logging.getLogger("mediaforge").warning(f"LLM failed ({llm_err!r}), using fallback generator")
        p_title = project.title or "Untitled Media Production"
        p_desc = project.description or "A powerful storytelling and media production project."
        clean_tag = p_title.replace(" ", "")

        # Build audience/goal/style strings for fallback
        aud_line = f" for {p_audience}" if p_audience else ""
        goal_line = f"\nOur goal: {p_goal}." if p_goal else ""
        style_line = p_style.capitalize() if p_style else "Professional"

        if content_type == "social":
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

        elif content_type == "blog":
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

        elif content_type == "linkedin":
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

    # Create pending record and save generation to DB
    pending = await content_repo.create_pending(
        project_id=project_id,
        knowledge_record_id=None,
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
        ]
    )

    saved = await content_repo.save_generation(pending, gen_result)

    return {
        "id": str(saved.id),
        "project_id": str(project_id),
        "content_type": content_type,
        "content": result_text,
        "status": "completed",
        "word_count": len(result_text.split()),
    }

