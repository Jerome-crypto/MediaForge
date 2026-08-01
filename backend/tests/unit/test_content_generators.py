"""Unit tests for content generators."""
from __future__ import annotations

import json
from unittest.mock import MagicMock

from app.ai.content_studio.generators.registry import (
    BlogGenerator,
    FacebookGenerator,
    ImpactStoryGenerator,
)


def test_facebook_generator_parses_versions():
    llm = MagicMock()
    llm.generate_sync.return_value = json.dumps(
        {
            "versions": [
                {"version": "short", "content": "Short FB post", "metadata": {"cta": "Join"}},
                {"version": "medium", "content": "Medium FB post"},
                {"version": "long", "content": "Long FB post"},
            ]
        }
    )
    result = FacebookGenerator(llm=llm).generate("context", "inspirational")
    assert result.content_type == "facebook_post"
    assert len(result.versions) == 3


def test_blog_generator_parses_article():
    llm = MagicMock()
    llm.generate_sync.return_value = json.dumps(
        {
            "versions": [
                {
                    "version": "long",
                    "title": "Impact Blog",
                    "content": "Introduction\n\nMain points\n\nConclusion",
                    "metadata": {"cta": "Read more"},
                }
            ]
        }
    )
    result = BlogGenerator(llm=llm).generate("context", "educational")
    assert result.versions[0].title == "Impact Blog"


def test_impact_story_generator():
    llm = MagicMock()
    llm.generate_sync.return_value = json.dumps(
        {
            "versions": [
                {
                    "version": "medium",
                    "title": "Changing Lives",
                    "content": "Background and challenge and intervention and outcome.",
                    "metadata": {"sections": ["Background", "Outcome"]},
                }
            ]
        }
    )
    result = ImpactStoryGenerator(llm=llm).generate("context", "advocacy")
    assert result.content_type == "impact_story"
