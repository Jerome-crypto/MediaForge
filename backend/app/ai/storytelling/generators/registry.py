"""Story generator registry."""
from __future__ import annotations

from app.ai.storytelling.generators.base import BaseStoryGenerator


class ImpactStoryGenerator(BaseStoryGenerator):
    prompt_name = "story_impact"
    story_type = "impact_story"


class SuccessStoryGenerator(BaseStoryGenerator):
    prompt_name = "story_success"
    story_type = "success_story"


class CaseStudyGenerator(BaseStoryGenerator):
    prompt_name = "story_case_study"
    story_type = "case_study"


class HumanInterestGenerator(BaseStoryGenerator):
    prompt_name = "story_human_interest"
    story_type = "human_interest"


class TestimonialGenerator(BaseStoryGenerator):
    prompt_name = "story_testimonial"
    story_type = "testimonial"


STORY_GENERATORS: dict[str, BaseStoryGenerator] = {
    "impact_story": ImpactStoryGenerator(),
    "success_story": SuccessStoryGenerator(),
    "case_study": CaseStudyGenerator(),
    "human_interest": HumanInterestGenerator(),
    "testimonial": TestimonialGenerator(),
}
