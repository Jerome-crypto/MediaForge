"""Podcast episode engine."""
from __future__ import annotations

from app.ai.podcast.context import build_podcast_context
from app.ai.podcast.generators.base import PodcastEpisodeGenerator
from app.ai.podcast.quality_analyzer import PodcastQualityAnalyzer
from app.ai.podcast.schemas import PodcastGenerationResult
from app.core.errors import ValidationError
from app.models.podcast import PodcastAudience, PodcastFormat, PodcastTemplate


class PodcastEngine:
    def __init__(self) -> None:
        self._generator = PodcastEpisodeGenerator()
        self._quality = PodcastQualityAnalyzer()

    def generate_episode(
        self,
        *,
        knowledge_record,
        podcast_format: str,
        audience: str,
        template_type: str,
        transcript: str | None = None,
        supplemental_text: str | None = None,
        story=None,
    ) -> PodcastGenerationResult:
        self._validate(podcast_format, audience, template_type)
        context = build_podcast_context(
            knowledge_record,
            transcript=transcript,
            supplemental_text=supplemental_text,
            story=story,
        )
        result = self._generator.generate(context, podcast_format, audience, template_type)
        analysis_text = result.show_notes_content or ""
        if result.scripts:
            analysis_text = max(result.scripts, key=lambda s: len(s.content)).content
        if analysis_text:
            result.score = self._quality.analyze(analysis_text, podcast_format, audience)
        return result

    @staticmethod
    def _validate(podcast_format: str, audience: str, template_type: str) -> None:
        valid_formats = {item.value for item in PodcastFormat}
        valid_audiences = {item.value for item in PodcastAudience}
        valid_templates = {item.value for item in PodcastTemplate}
        if podcast_format not in valid_formats:
            raise ValidationError(f"invalid podcast_format. allowed: {sorted(valid_formats)}")
        if audience not in valid_audiences:
            raise ValidationError(f"invalid audience. allowed: {sorted(valid_audiences)}")
        if template_type not in valid_templates:
            raise ValidationError(f"invalid template_type. allowed: {sorted(valid_templates)}")
