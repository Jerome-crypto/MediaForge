"""Narrative engine for storytelling studio."""
from __future__ import annotations

from app.ai.storytelling.context import build_story_context
from app.ai.storytelling.framework_selector import StoryFrameworkSelector
from app.ai.storytelling.generators.registry import STORY_GENERATORS
from app.ai.storytelling.quality_analyzer import StoryQualityAnalyzer
from app.ai.storytelling.schemas import StoryGenerationResult
from app.core.errors import ValidationError
from app.models.story import StoryAudience, StoryFrameworkType, StoryType

VALID_STORY_TYPES = {item.value for item in StoryType}
VALID_AUDIENCES = {item.value for item in StoryAudience}
VALID_FRAMEWORKS = {item.value for item in StoryFrameworkType}


class NarrativeEngine:
    def __init__(self) -> None:
        self._framework_selector = StoryFrameworkSelector()
        self._quality_analyzer = StoryQualityAnalyzer()

    def generate_story(
        self,
        *,
        knowledge_record,
        story_type: str,
        audience: str,
        transcript: str | None = None,
        supplemental_text: str | None = None,
        framework_type: str | None = None,
    ) -> StoryGenerationResult:
        self._validate(story_type, audience)
        context = build_story_context(
            knowledge_record,
            transcript=transcript,
            supplemental_text=supplemental_text,
        )

        selected_framework = framework_type or self._framework_selector.select(
            context, story_type, audience
        )
        if selected_framework not in VALID_FRAMEWORKS:
            selected_framework = "challenge_action_impact"

        generator = STORY_GENERATORS.get(story_type)
        if generator is None:
            raise ValidationError(f"unsupported story type: {story_type}")

        result = generator.generate(context, audience, selected_framework)
        if result.versions:
            best = max(result.versions, key=lambda x: len(x.content))
            result.score = self._quality_analyzer.analyze(best.content, story_type, audience)
        return result

    @staticmethod
    def _validate(story_type: str, audience: str) -> None:
        if story_type not in VALID_STORY_TYPES:
            raise ValidationError(f"invalid story_type. allowed: {sorted(VALID_STORY_TYPES)}")
        if audience not in VALID_AUDIENCES:
            raise ValidationError(f"invalid audience. allowed: {sorted(VALID_AUDIENCES)}")
