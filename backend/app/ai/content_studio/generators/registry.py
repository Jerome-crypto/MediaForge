"""Platform-specific content generators."""
from __future__ import annotations

from app.ai.content_studio.generators.base import BaseContentGenerator


class FacebookGenerator(BaseContentGenerator):
    prompt_name = "facebook"
    content_type = "facebook_post"


class LinkedInGenerator(BaseContentGenerator):
    prompt_name = "linkedin"
    content_type = "linkedin_post"


class XPostGenerator(BaseContentGenerator):
    prompt_name = "x_post"
    content_type = "x_post"


class InstagramGenerator(BaseContentGenerator):
    prompt_name = "instagram"
    content_type = "instagram_caption"


class BlogGenerator(BaseContentGenerator):
    prompt_name = "blog"
    content_type = "blog_article"


class ImpactStoryGenerator(BaseContentGenerator):
    prompt_name = "impact_story"
    content_type = "impact_story"


class DonorUpdateGenerator(BaseContentGenerator):
    prompt_name = "donor_update"
    content_type = "donor_update"


GENERATORS: dict[str, BaseContentGenerator] = {
    "facebook_post": FacebookGenerator(),
    "linkedin_post": LinkedInGenerator(),
    "x_post": XPostGenerator(),
    "instagram_caption": InstagramGenerator(),
    "blog_article": BlogGenerator(),
    "impact_story": ImpactStoryGenerator(),
    "donor_update": DonorUpdateGenerator(),
}
