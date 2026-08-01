"""Unit tests for content prompt loader."""
from __future__ import annotations

from app.ai.prompts.loader import load_prompt, render_prompt


def test_load_facebook_prompt() -> None:
    prompt = load_prompt("facebook")
    assert "{knowledge_context}" in prompt
    assert "{tone}" in prompt


def test_render_blog_prompt() -> None:
    rendered = render_prompt("blog", knowledge_context="summary text", tone="professional")
    assert "summary text" in rendered
    assert "professional" in rendered
