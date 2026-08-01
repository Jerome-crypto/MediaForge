"""Base content generator using prompt templates and LLM."""
from __future__ import annotations

import json
import re
from typing import Any

from app.ai.content_studio.schemas import GenerationResult, VersionResult
from app.ai.prompts.loader import render_prompt
from app.ai.providers.ollama import OllamaProvider, get_llm_provider


class BaseContentGenerator:
    prompt_name: str = ""
    content_type: str = ""

    def __init__(self, llm: OllamaProvider | None = None) -> None:
        self._llm = llm or get_llm_provider()

    def generate(self, context: str, tone: str) -> GenerationResult:
        prompt = render_prompt(self.prompt_name, knowledge_context=context, tone=tone)
        raw = self._llm.generate_sync(prompt, json_mode=True)
        versions = self._parse_versions(raw)
        return GenerationResult(content_type=self.content_type, tone=tone, versions=versions)

    def _parse_versions(self, raw: str) -> list[VersionResult]:
        data = self._parse_json(raw)
        versions_data = data.get("versions", [])
        if not isinstance(versions_data, list):
            versions_data = [data]

        results: list[VersionResult] = []
        for item in versions_data:
            if not isinstance(item, dict):
                continue
            version = str(item.get("version", "medium"))
            content = str(item.get("content", "")).strip()
            if not content:
                continue
            metadata = item.get("metadata", {})
            if not isinstance(metadata, dict):
                metadata = {}
            results.append(
                VersionResult(
                    version=version,
                    title=item.get("title"),
                    content=content,
                    metadata=metadata,
                )
            )
        return results

    @staticmethod
    def _parse_json(raw: str) -> dict[str, Any]:
        text = raw.strip()
        fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
        if fence:
            text = fence.group(1).strip()
        try:
            parsed = json.loads(text)
            return parsed if isinstance(parsed, dict) else {}
        except json.JSONDecodeError:
            return {}
