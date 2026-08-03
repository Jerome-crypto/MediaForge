"""Templates management API router for production templates."""
from __future__ import annotations

from typing import Any
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

router = APIRouter(prefix="/templates", tags=["templates"])


class TemplateResponse(BaseModel):
    id: str
    title: str
    category: str
    description: str
    emoji: str
    uses: int
    estimated_time: str
    suggested_content_type: str
    suggested_style: str
    default_prompt: str
    default_aspect_ratio: str
    default_voice_tone: str


TEMPLATES_DATA: list[dict[str, Any]] = [
    {
        "id": "ngo-impact-story",
        "title": "NGO Impact Story",
        "category": "NGO",
        "description": "Showcase your organisation's real-world impact with compelling narration, beneficiary stories, and data.",
        "emoji": "🌍",
        "uses": 284,
        "estimated_time": "~5 min",
        "suggested_content_type": "documentary",
        "suggested_style": "community",
        "default_prompt": "Create an inspiring NGO impact story highlighting community transformation, beneficiary voices, and measurable outcome metrics.",
        "default_aspect_ratio": "16:9",
        "default_voice_tone": "Warm & Engaging",
    },
    {
        "id": "fundraising-campaign",
        "title": "Fundraising Campaign",
        "category": "NGO",
        "description": "Urgency-driven appeal video with clear Call-To-Actions for donors, supporters, and partner sponsors.",
        "emoji": "💚",
        "uses": 197,
        "estimated_time": "~6 min",
        "suggested_content_type": "story",
        "suggested_style": "inspirational",
        "default_prompt": "Craft a persuasive fundraising campaign video detailing urgent community needs, real human impact, and immediate donor support CTAs.",
        "default_aspect_ratio": "16:9",
        "default_voice_tone": "Authoritative",
    },
    {
        "id": "church-announcement",
        "title": "Church Announcement",
        "category": "Church",
        "description": "Warm, inviting announcement video for upcoming services, ministry events, and community outreach.",
        "emoji": "✝️",
        "uses": 143,
        "estimated_time": "~3 min",
        "suggested_content_type": "social",
        "suggested_style": "inspirational",
        "default_prompt": "Produce a warm church service announcement inviting local members to upcoming fellowship events and weekend services.",
        "default_aspect_ratio": "9:16",
        "default_voice_tone": "Warm & Engaging",
    },
    {
        "id": "school-event-highlight",
        "title": "School Event Highlight",
        "category": "School",
        "description": "Celebratory recap of graduations, sports days, science fairs, or school performance assemblies.",
        "emoji": "🏫",
        "uses": 89,
        "estimated_time": "~4 min",
        "suggested_content_type": "highlights",
        "suggested_style": "educational",
        "default_prompt": "Summarize key highlights from school graduation day including student achievements, principal address, and parent feedback.",
        "default_aspect_ratio": "16:9",
        "default_voice_tone": "Clear & Calm",
    },
    {
        "id": "business-promotion",
        "title": "Business Promotion",
        "category": "Business",
        "description": "Professional product or service showcase optimized for pitch decks, LinkedIn, and social media campaigns.",
        "emoji": "📈",
        "uses": 321,
        "estimated_time": "~4 min",
        "suggested_content_type": "marketing",
        "suggested_style": "professional",
        "default_prompt": "High-impact promotional script highlighting key value propositions, problem solving, customer testomonials, and product overview.",
        "default_aspect_ratio": "16:9",
        "default_voice_tone": "Authoritative",
    },
    {
        "id": "podcast-episode",
        "title": "Podcast Episode",
        "category": "Podcast",
        "description": "Full episode production from raw recording to polished audio script, intro/outro, and social clips.",
        "emoji": "🎙️",
        "uses": 412,
        "estimated_time": "~8 min",
        "suggested_content_type": "podcast",
        "suggested_style": "documentary",
        "default_prompt": "Structure a multi-speaker podcast script with engaging intro, key discussion topics, guest Q&A, and conclusion takeaways.",
        "default_aspect_ratio": "16:9",
        "default_voice_tone": "Warm & Engaging",
    },
    {
        "id": "community-report",
        "title": "Community Report",
        "category": "Community",
        "description": "Document and share community achievements, local council progress, and grassroots initiatives.",
        "emoji": "📊",
        "uses": 76,
        "estimated_time": "~6 min",
        "suggested_content_type": "news",
        "suggested_style": "community",
        "default_prompt": "Draft a comprehensive community progress report outlining local development projects, stakeholder contributions, and next milestones.",
        "default_aspect_ratio": "16:9",
        "default_voice_tone": "Trustworthy",
    },
    {
        "id": "mini-documentary",
        "title": "Mini Documentary",
        "category": "Documentary",
        "description": "Intimate, story-driven short documentary format perfect for advocacy, historical recaps, and awareness.",
        "emoji": "🎬",
        "uses": 158,
        "estimated_time": "~10 min",
        "suggested_content_type": "documentary",
        "suggested_style": "documentary",
        "default_prompt": "Produce a narrative mini-documentary exploring local history, subject interviews, contextual narration, and emotional resolution.",
        "default_aspect_ratio": "16:9",
        "default_voice_tone": "Authoritative",
    },
    {
        "id": "refugee-led-story",
        "title": "Refugee-Led Story",
        "category": "NGO",
        "description": "Dignified, first-person storytelling format for refugee and displaced community advocacy.",
        "emoji": "🤝",
        "uses": 63,
        "estimated_time": "~7 min",
        "suggested_content_type": "story",
        "suggested_style": "community",
        "default_prompt": "Create an empowering first-person narrative focusing on resilience, refugee talent, education opportunities, and social inclusion.",
        "default_aspect_ratio": "16:9",
        "default_voice_tone": "Trustworthy",
    },
    {
        "id": "educational-explainer",
        "title": "Educational Explainer",
        "category": "School",
        "description": "Clear, engaging explainer video breakdown on complex topics for students, staff, and general learners.",
        "emoji": "📚",
        "uses": 201,
        "estimated_time": "~5 min",
        "suggested_content_type": "education",
        "suggested_style": "educational",
        "default_prompt": "Structure a step-by-step educational explainer breaking down core concepts into intuitive visual steps and easy summary points.",
        "default_aspect_ratio": "16:9",
        "default_voice_tone": "Clear & Calm",
    },
]


@router.get("", response_model=list[TemplateResponse])
def list_templates(category: str | None = None, query: str | None = None) -> list[TemplateResponse]:
    result = TEMPLATES_DATA
    if category and category.lower() != "all":
        result = [t for t in result if t["category"].lower() == category.lower()]
    if query:
        q = query.lower().strip()
        result = [
            t for t in result
            if q in t["title"].lower() or q in t["description"].lower() or q in t["category"].lower()
        ]
    return [TemplateResponse(**t) for t in result]


@router.get("/{template_id}", response_model=TemplateResponse)
def get_template(template_id: str) -> TemplateResponse:
    for t in TEMPLATES_DATA:
        if t["id"] == template_id:
            return TemplateResponse(**t)
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found")
