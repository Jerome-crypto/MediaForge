"""Story quality analyzer."""
from __future__ import annotations

import json
import re
from typing import Any

from app.ai.prompts.loader import render_prompt
from app.ai.providers.ollama import OllamaProvider, get_llm_provider
from app.ai.storytelling.schemas import StoryScoreResult


class StoryQualityAnalyzer:
    def __init__(self, llm: OllamaProvider | None = None) -> None:
        self._llm = llm or get_llm_provider()

    def analyze(self, story_text: str, story_type: str, audience: str) -> StoryScoreResult:
        prompt = render_prompt(
            "story_quality",
            story_text=story_text[:12000],
            story_type=story_type,
            audience=audience,
        )
        raw = self._llm.generate_sync(prompt, json_mode=True)
        data = self._parse_json(raw)
        return StoryScoreResult(
            clarity=float(data.get("clarity", 0)),
            emotional_strength=float(data.get("emotional_strength", 0)),
            narrative_flow=float(data.get("narrative_flow", 0)),
            persuasiveness=float(data.get("persuasiveness", 0)),
            completeness=float(data.get("completeness", 0)),
            overall_score=float(data.get("overall_score", 0)),
            analysis_notes=(data.get("analysis_notes") if isinstance(data.get("analysis_notes"), str) else None),
        )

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
