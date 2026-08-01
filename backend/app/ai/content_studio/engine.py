"""Centralized content generation engine."""
from __future__ import annotations

from app.ai.content_studio.context import build_knowledge_context
from app.ai.content_studio.generators.registry import GENERATORS
from app.ai.content_studio.schemas import GenerationResult
from app.core.errors import ValidationError
from app.models.generated_content import ContentTone, StudioContentType
from app.models.knowledge import KnowledgeRecord

VALID_CONTENT_TYPES = {t.value for t in StudioContentType}
VALID_TONES = {t.value for t in ContentTone}


class ContentGenerationEngine:
    def generate(
        self,
        record: KnowledgeRecord,
        content_type: str,
        tone: str,
        *,
        transcript: str | None = None,
    ) -> GenerationResult:
        self._validate(content_type, tone)
        generator = GENERATORS.get(content_type)
        if generator is None:
            raise ValidationError(f"unsupported content type: {content_type}")

        context = build_knowledge_context(record, transcript=transcript)
        return generator.generate(context, tone)

    def generate_batch(
        self,
        record: KnowledgeRecord,
        content_types: list[str],
        tone: str,
        *,
        transcript: str | None = None,
    ) -> list[GenerationResult]:
        return [
            self.generate(record, content_type, tone, transcript=transcript)
            for content_type in content_types
        ]

    @staticmethod
    def _validate(content_type: str, tone: str) -> None:
        if content_type not in VALID_CONTENT_TYPES:
            raise ValidationError(
                f"invalid content_type. allowed: {sorted(VALID_CONTENT_TYPES)}"
            )
        if tone not in VALID_TONES:
            raise ValidationError(f"invalid tone. allowed: {sorted(VALID_TONES)}")
