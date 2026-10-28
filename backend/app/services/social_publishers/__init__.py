"""Social media platform publishers registry."""
from __future__ import annotations

from app.services.social_publishers.base import BaseSocialPublisher, PublishResult
from app.services.social_publishers.linkedin import LinkedInPublisher
from app.services.social_publishers.meta import FacebookPublisher, InstagramPublisher
from app.services.social_publishers.twitter import TwitterPublisher
from app.services.social_publishers.youtube import YouTubePublisher

_PUBLISHERS: dict[str, BaseSocialPublisher] = {
    "twitter": TwitterPublisher(),
    "linkedin": LinkedInPublisher(),
    "facebook": FacebookPublisher(),
    "instagram": InstagramPublisher(),
    "youtube": YouTubePublisher(),
}


def get_social_publisher(platform: str) -> BaseSocialPublisher | None:
    if not isinstance(platform, str):
        return None
    return _PUBLISHERS.get(platform.lower().strip())
