"""Unit tests for prompt loader."""
from __future__ import annotations

import pytest

from app.ai.prompts.loader import PromptNotFoundError, load_prompt, render_prompt


def test_load_knowledge_prompt() -> None:
    prompt = load_prompt("knowledge")
    assert "short_summary" in prompt
    assert "{transcript}" in prompt


def test_render_prompt_substitutes_variables() -> None:
    rendered = render_prompt("keywords", transcript="hello world")
    assert "hello world" in rendered
    assert "{transcript}" not in rendered


def test_missing_prompt_raises() -> None:
    with pytest.raises(PromptNotFoundError):
        load_prompt("nonexistent_prompt_xyz")
