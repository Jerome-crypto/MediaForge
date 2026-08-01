"""Prompt registry loader — reads markdown templates from app/ai/prompts/."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

PROMPTS_DIR = Path(__file__).parent


class PromptNotFoundError(FileNotFoundError):
    pass


@lru_cache(maxsize=32)
def load_prompt(name: str) -> str:
    """Load a prompt template by name (without .md extension)."""
    path = PROMPTS_DIR / f"{name}.md"
    if not path.exists():
        raise PromptNotFoundError(f"prompt not found: {name}")
    return path.read_text(encoding="utf-8").strip()


def render_prompt(name: str, **variables: str) -> str:
    """Load and format a prompt template with variables."""
    template = load_prompt(name)
    return template.format(**variables)
