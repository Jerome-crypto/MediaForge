"""Unit tests for knowledge generation service."""
from __future__ import annotations

import json

from app.ai.knowledge.service import KnowledgeGenerationService


class _FakeLLM:
    def generate_sync(
        self, prompt: str, *, system_prompt: str | None = None, json_mode: bool = False
    ) -> str:
        if "short_summary" in prompt and "medium_summary" in prompt and "detailed_summary" in prompt:
            if "keywords" in prompt and "topics" in prompt:
                return json.dumps(
                    {
                        "short_summary": "Short podcast summary.",
                        "medium_summary": "Medium length summary about entrepreneurship.",
                        "detailed_summary": "Detailed summary " * 50,
                        "keywords": ["entrepreneurship", "startup"],
                        "topics": [{"name": "Business", "is_primary": True}],
                        "entities": [{"entity_type": "person", "name": "Host", "context": None}],
                        "sentiment": "positive",
                        "content_type": "podcast",
                        "language": "en",
                        "audience_type": "business",
                        "content_intent": "educate",
                        "complexity_level": "intermediate",
                        "audience_level": "beginner",
                        "key_takeaways": ["Takeaway one"],
                        "frequently_mentioned_ideas": ["growth"],
                        "important_quotes": [{"text": "Quote here", "speaker": "Host"}],
                        "action_items": ["Follow up"],
                        "recommendations": ["Share widely"],
                    }
                )
            return json.dumps(
                {
                    "short_summary": "Short.",
                    "medium_summary": "Medium.",
                    "detailed_summary": "Detailed.",
                }
            )
        if '"keywords"' in prompt:
            return json.dumps({"keywords": ["alpha", "beta"]})
        if '"topics"' in prompt:
            return json.dumps({"topics": [{"name": "Topic A", "is_primary": True}]})
        if '"entities"' in prompt:
            return json.dumps({"entities": [{"entity_type": "org", "name": "Acme"}]})
        return "{}"

    async def health_check(self) -> bool:
        return True


def test_generate_full_profile() -> None:
    service = KnowledgeGenerationService(llm=_FakeLLM())
    profile = service.generate_full("Podcast about entrepreneurship.")
    assert profile.short_summary
    assert profile.medium_summary
    assert len(profile.keywords) == 2
    assert profile.audience_type == "business"
    assert profile.content_intent == "educate"
    assert len(profile.key_takeaways) == 1
    assert len(profile.important_quotes) == 1


def test_regenerate_summary() -> None:
    service = KnowledgeGenerationService(llm=_FakeLLM())
    result = service.regenerate_summary("Some transcript")
    assert "short_summary" in result


def test_regenerate_keywords_and_topics() -> None:
    service = KnowledgeGenerationService(llm=_FakeLLM())
    keywords = service.regenerate_keywords("Some transcript")
    assert keywords == ["alpha", "beta"]
    topics = service.regenerate_topics("Some transcript")
    assert topics[0].name == "Topic A"


def test_regenerate_classification() -> None:
    # classification prompt doesn't match _FakeLLM branches — use dedicated fake
    class _ClsLLM(_FakeLLM):
        def generate_sync(self, prompt, **kwargs):
            return json.dumps(
                {
                    "content_type": "meeting",
                    "sentiment": "neutral",
                    "audience_type": "ngo",
                    "content_intent": "inform",
                    "complexity_level": "beginner",
                    "audience_level": "beginner",
                }
            )

    result = KnowledgeGenerationService(llm=_ClsLLM()).regenerate_classification("text")
    assert result["audience_type"] == "ngo"


def test_regenerate_entities() -> None:
    service = KnowledgeGenerationService(llm=_FakeLLM())
    entities = service.regenerate_entities("Some transcript")
    assert entities[0].name == "Acme"
