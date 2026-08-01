"""Unit tests for story framework selector."""
from __future__ import annotations

import json
from unittest.mock import MagicMock

from app.ai.storytelling.framework_selector import StoryFrameworkSelector


def test_framework_selector_returns_framework():
    llm = MagicMock()
    llm.generate_sync.return_value = json.dumps(
        {"framework_type": "community_transformation", "reasoning": "Best fit"}
    )
    selected = StoryFrameworkSelector(llm=llm).select("context", "impact_story", "donors")
    assert selected == "community_transformation"
