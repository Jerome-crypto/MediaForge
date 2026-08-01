"""Base story generator using prompt templates and LLM."""
from __future__ import annotations

import json
import re
from typing import Any

from app.ai.prompts.loader import render_prompt
from app.ai.providers.ollama import OllamaProvider, get_llm_provider
from app.ai.storytelling.schemas import StoryGenerationResult, StoryQuoteResult, StoryVersionResult


class BaseStoryGenerator:
    prompt_name: str = ""
    story_type: str = ""

    def __init__(self, llm: OllamaProvider | None = None) -> None:
        self._llm = llm or get_llm_provider()

    def generate(self, story_context: str, audience: str, framework_type: str) -> StoryGenerationResult:
        prompt = render_prompt(
            self.prompt_name,
            story_context=story_context,
            audience=audience,
            framework_type=framework_type,
        )
        raw = self._llm.generate_sync(prompt, json_mode=True)
        data = self._parse_json(raw)
        versions = self._parse_versions(data)
        quotes = self._parse_quotes(data)
        arc = data.get("story_arc", {}) if isinstance(data.get("story_arc"), dict) else {}
        return StoryGenerationResult(
            story_type=self.story_type,
            audience=audience,
            framework_type=framework_type,
            arc_beginning=self._safe_str(arc.get("beginning")),
            arc_conflict=self._safe_str(arc.get("conflict")),
            arc_challenge=self._safe_str(arc.get("challenge")),
            arc_action=self._safe_str(arc.get("action")),
            arc_result=self._safe_str(arc.get("result")),
            arc_future_direction=self._safe_str(arc.get("future_direction")),
            versions=versions,
            quotes=quotes,
        )

    def _parse_versions(self, data: dict[str, Any]) -> list[StoryVersionResult]:
        items = data.get("versions", [])
        if not isinstance(items, list):
            items = [data]
        result: list[StoryVersionResult] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            content = self._safe_str(item.get("content"))
            if not content:
                continue
            metadata = item.get("metadata", {})
            if not isinstance(metadata, dict):
                metadata = {}
            result.append(
                StoryVersionResult(
                    version=self._safe_str(item.get("version")) or "medium",
                    title=self._safe_str(item.get("title")),
                    content=content,
                    metadata=metadata,
                )
            )
        return result

    def _parse_quotes(self, data: dict[str, Any]) -> list[StoryQuoteResult]:
        items = data.get("quotes", [])
        if not isinstance(items, list):
            return []
        quotes: list[StoryQuoteResult] = []
        for idx, item in enumerate(items):
            if not isinstance(item, dict):
                continue
            text = self._safe_str(item.get("quote_text"))
            if not text:
                continue
            quotes.append(
                StoryQuoteResult(
                    quote_type=self._safe_str(item.get("quote_type")) or "key_quote",
                    quote_text=text,
                    speaker=self._safe_str(item.get("speaker")),
                    rank=int(item.get("rank", idx + 1)),
                )
            )
        return quotes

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

    @staticmethod
    def _safe_str(value: object | None) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None
