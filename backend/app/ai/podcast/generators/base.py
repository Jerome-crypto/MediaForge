"""Base podcast episode generator."""
from __future__ import annotations

import json
import re
from typing import Any

from app.ai.podcast.schemas import (
    PodcastChapterResult,
    PodcastGenerationResult,
    PodcastScriptResult,
)
from app.ai.prompts.loader import render_prompt
from app.ai.providers.ollama import OllamaProvider, get_llm_provider


class PodcastEpisodeGenerator:
    prompt_name = "podcast_episode"

    def __init__(self, llm: OllamaProvider | None = None) -> None:
        self._llm = llm or get_llm_provider()

    def generate(
        self,
        context: str,
        podcast_format: str,
        audience: str,
        template_type: str,
    ) -> PodcastGenerationResult:
        prompt = render_prompt(
            self.prompt_name,
            podcast_context=context,
            podcast_format=podcast_format,
            audience=audience,
            template_type=template_type,
        )
        raw = self._llm.generate_sync(prompt, json_mode=True)
        data = self._parse_json(raw)
        return self._to_result(data, podcast_format, audience, template_type)

    def _to_result(
        self,
        data: dict[str, Any],
        podcast_format: str,
        audience: str,
        template_type: str,
    ) -> PodcastGenerationResult:
        titles = data.get("title_options", {})
        if not isinstance(titles, dict):
            titles = {}

        descriptions = data.get("descriptions", {})
        if not isinstance(descriptions, dict):
            descriptions = {}

        takeaways = data.get("key_takeaways", {})
        if not isinstance(takeaways, dict):
            takeaways = {}

        outline = data.get("outline", {})
        if not isinstance(outline, dict):
            outline = {}

        questions = data.get("interview_questions", [])
        if not isinstance(questions, list):
            questions = []

        chapters: list[PodcastChapterResult] = []
        for idx, item in enumerate(data.get("chapters", []) if isinstance(data.get("chapters"), list) else []):
            if not isinstance(item, dict):
                continue
            chapters.append(
                PodcastChapterResult(
                    timestamp_label=str(item.get("timestamp", item.get("timestamp_label", "00:00"))),
                    title=str(item.get("title", "")),
                    description=item.get("description") if isinstance(item.get("description"), str) else None,
                    rank=int(item.get("rank", idx + 1)),
                )
            )

        scripts: list[PodcastScriptResult] = []
        for item in data.get("scripts", []) if isinstance(data.get("scripts"), list) else []:
            if not isinstance(item, dict):
                continue
            content = str(item.get("content", "")).strip()
            if not content:
                continue
            metadata = item.get("metadata", {})
            if not isinstance(metadata, dict):
                metadata = {}
            scripts.append(
                PodcastScriptResult(
                    script_type=str(item.get("script_type", "full_script")),
                    content=content,
                    metadata=metadata,
                )
            )

        show_notes = data.get("show_notes", {})
        if not isinstance(show_notes, dict):
            show_notes = {}

        return PodcastGenerationResult(
            podcast_format=podcast_format,
            audience=audience,
            template_type=template_type,
            working_title=data.get("working_title") if isinstance(data.get("working_title"), str) else None,
            title_options={str(k): [str(t) for t in v] for k, v in titles.items() if isinstance(v, list)},
            descriptions={str(k): str(v) for k, v in descriptions.items()},
            key_takeaways={str(k): [str(t) for t in v] for k, v in takeaways.items() if isinstance(v, list)},
            outline=outline,
            interview_questions=[str(q) for q in questions],
            chapters=chapters,
            show_notes_content=str(show_notes.get("content", "")),
            show_notes_metadata=show_notes.get("metadata", {}) if isinstance(show_notes.get("metadata"), dict) else {},
            scripts=scripts,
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
