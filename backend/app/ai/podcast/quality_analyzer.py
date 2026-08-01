"""Podcast quality analyzer."""
from __future__ import annotations

import json
import re
from typing import Any

from app.ai.prompts.loader import render_prompt
from app.ai.providers.ollama import OllamaProvider, get_llm_provider
from app.ai.podcast.schemas import PodcastScoreResult


class PodcastQualityAnalyzer:
    def __init__(self, llm: OllamaProvider | None = None) -> None:
        self._llm = llm or get_llm_provider()

    def analyze(self, episode_text: str, podcast_format: str, audience: str) -> PodcastScoreResult:
        prompt = render_prompt(
            "podcast_quality",
            episode_text=episode_text[:12000],
            podcast_format=podcast_format,
            audience=audience,
        )
        raw = self._llm.generate_sync(prompt, json_mode=True)
        data = self._parse_json(raw)
        return PodcastScoreResult(
            structure=float(data.get("structure", 0)),
            clarity=float(data.get("clarity", 0)),
            engagement=float(data.get("engagement", 0)),
            flow=float(data.get("flow", 0)),
            audience_fit=float(data.get("audience_fit", 0)),
            overall_score=float(data.get("overall_score", 0)),
            analysis_notes=data.get("analysis_notes") if isinstance(data.get("analysis_notes"), str) else None,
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
