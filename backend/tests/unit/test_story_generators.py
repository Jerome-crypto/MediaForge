"""Unit tests for story generators."""
from __future__ import annotations

import json
from unittest.mock import MagicMock

from app.ai.storytelling.generators.registry import (
    CaseStudyGenerator,
    ImpactStoryGenerator,
    SuccessStoryGenerator,
)


def test_impact_story_generator():
    llm = MagicMock()
    llm.generate_sync.return_value = json.dumps(
        {
            "story_arc": {"beginning": "B", "result": "R"},
            "versions": [{"version": "short", "title": "Impact", "content": "Story text"}],
            "quotes": [{"quote_type": "impact_quote", "quote_text": "Quote"}],
        }
    )
    result = ImpactStoryGenerator(llm=llm).generate("ctx", "donors", "challenge_action_impact")
    assert result.story_type == "impact_story"
    assert result.versions[0].title == "Impact"


def test_success_story_generator():
    llm = MagicMock()
    llm.generate_sync.return_value = json.dumps(
        {"versions": [{"version": "medium", "content": "Success story"}]}
    )
    result = SuccessStoryGenerator(llm=llm).generate("ctx", "partners", "hero_journey")
    assert result.story_type == "success_story"


def test_case_study_generator():
    llm = MagicMock()
    llm.generate_sync.return_value = json.dumps(
        {"versions": [{"version": "long", "content": "Case study details"}]}
    )
    result = CaseStudyGenerator(llm=llm).generate(
        "ctx",
        "government_stakeholders",
        "problem_solution_outcome",
    )
    assert result.story_type == "case_study"
