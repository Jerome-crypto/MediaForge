"""Knowledge generation service — uses prompt registry and LLM provider."""
from __future__ import annotations

import json
from typing import Any

from app.ai.knowledge.schemas import (
    KnowledgeEntity,
    KnowledgeProfile,
    KnowledgeQuote,
    KnowledgeTopic,
)
from app.ai.prompts.loader import render_prompt
from app.ai.providers.base import LLMProvider
from app.ai.providers.ollama import get_llm_provider

MAX_TRANSCRIPT_CHARS = 12000


class KnowledgeGenerationService:
    """Generate structured knowledge profiles from transcripts."""

    def __init__(self, llm: LLMProvider | None = None) -> None:
        self._llm = llm or get_llm_provider()

    def generate_full(self, transcript: str, *, language: str | None = None) -> KnowledgeProfile:
        if not transcript.strip():
            raise ValueError("transcript is empty")
        prompt = render_prompt("knowledge", transcript=transcript[:MAX_TRANSCRIPT_CHARS])
        raw = self._llm.generate_sync(prompt, json_mode=True)
        return self._parse_full(raw, fallback_language=language)

    def regenerate_summary(self, transcript: str) -> dict[str, str]:
        prompt = render_prompt("summary", transcript=transcript[:MAX_TRANSCRIPT_CHARS])
        raw = self._llm.generate_sync(prompt, json_mode=True)
        data = json.loads(raw)
        return {
            "short_summary": data.get("short_summary", ""),
            "medium_summary": data.get("medium_summary", ""),
            "detailed_summary": data.get("detailed_summary", ""),
        }

    def regenerate_keywords(self, transcript: str) -> list[str]:
        prompt = render_prompt("keywords", transcript=transcript[:MAX_TRANSCRIPT_CHARS])
        raw = self._llm.generate_sync(prompt, json_mode=True)
        data = json.loads(raw)
        return [k for k in data.get("keywords", []) if isinstance(k, str)][:10]

    def regenerate_topics(self, transcript: str) -> list[KnowledgeTopic]:
        prompt = render_prompt("topics", transcript=transcript[:MAX_TRANSCRIPT_CHARS])
        raw = self._llm.generate_sync(prompt, json_mode=True)
        data = json.loads(raw)
        return [
            KnowledgeTopic(name=t["name"], is_primary=bool(t.get("is_primary", False)))
            for t in data.get("topics", [])
            if t.get("name")
        ]

    def regenerate_classification(self, transcript: str) -> dict[str, str]:
        prompt = render_prompt("classification", transcript=transcript[:MAX_TRANSCRIPT_CHARS])
        raw = self._llm.generate_sync(prompt, json_mode=True)
        return json.loads(raw)

    def regenerate_entities(self, transcript: str) -> list[KnowledgeEntity]:
        prompt = render_prompt("entities", transcript=transcript[:MAX_TRANSCRIPT_CHARS])
        raw = self._llm.generate_sync(prompt, json_mode=True)
        data = json.loads(raw)
        return [
            KnowledgeEntity(
                entity_type=e.get("entity_type", "other"),
                name=e["name"],
                context=e.get("context"),
            )
            for e in data.get("entities", [])
            if e.get("name")
        ]

    async def health_check(self) -> bool:
        return await self._llm.health_check()

    def _parse_full(self, raw: str, *, fallback_language: str | None) -> KnowledgeProfile:
        data: dict[str, Any] = json.loads(raw)
        topics = [
            KnowledgeTopic(name=t["name"], is_primary=bool(t.get("is_primary", False)))
            for t in data.get("topics", [])
            if t.get("name")
        ]
        entities = [
            KnowledgeEntity(
                entity_type=e.get("entity_type", "other"),
                name=e["name"],
                context=e.get("context"),
            )
            for e in data.get("entities", [])
            if e.get("name")
        ]
        quotes = [
            KnowledgeQuote(
                text=q["text"],
                speaker=q.get("speaker"),
                context=q.get("context"),
            )
            for q in data.get("important_quotes", [])
            if q.get("text")
        ]
        return KnowledgeProfile(
            short_summary=data.get("short_summary", ""),
            medium_summary=data.get("medium_summary", ""),
            detailed_summary=data.get("detailed_summary", ""),
            keywords=[k for k in data.get("keywords", []) if isinstance(k, str)][:10],
            topics=topics,
            entities=entities,
            sentiment=data.get("sentiment", "neutral"),
            content_type=data.get("content_type", "other"),
            language=data.get("language") or fallback_language or "en",
            audience_type=data.get("audience_type", "general"),
            content_intent=data.get("content_intent", "inform"),
            complexity_level=data.get("complexity_level", "intermediate"),
            audience_level=data.get("audience_level", "intermediate"),
            key_takeaways=[t for t in data.get("key_takeaways", []) if isinstance(t, str)],
            frequently_mentioned_ideas=[
                i for i in data.get("frequently_mentioned_ideas", []) if isinstance(i, str)
            ],
            important_quotes=quotes,
            action_items=[a for a in data.get("action_items", []) if isinstance(a, str)],
            recommendations=[r for r in data.get("recommendations", []) if isinstance(r, str)],
        )
