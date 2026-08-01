"""Framework selection for storytelling."""
from __future__ import annotations

import json
import re
from typing import Any

from app.ai.prompts.loader import render_prompt
from app.ai.providers.ollama import OllamaProvider, get_llm_provider


class StoryFrameworkSelector:
    def __init__(self, llm: OllamaProvider | None = None) -> None:
        self._llm = llm or get_llm_provider()

    def select(self, story_context: str, story_type: str, audience: str) -> str:
        prompt = render_prompt(
            "story_framework_selector",
            story_context=story_context,
            story_type=story_type,
            audience=audience,
        )
        raw = self._llm.generate_sync(prompt, json_mode=True)
        data = self._parse_json(raw)
        framework = str(data.get("framework_type", "challenge_action_impact")).strip()
        return framework or "challenge_action_impact"

    @staticmethod
    def _parse_json(raw: str) -> dict[str, Any]:
        text = raw.strip()
        fenced = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
        if fenced:
            text = fenced.group(1).strip()
        try:
            parsed = json.loads(text)
            return parsed if isinstance(parsed, dict) else {}
        except json.JSONDecodeError:
            return {}
