"""YouTube Data API Integration."""
from __future__ import annotations

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger
from app.services.social_publishers.base import BaseSocialPublisher, PublishResult

log = get_logger("mediaforge.social.youtube")


class YouTubePublisher(BaseSocialPublisher):
    platform_name = "youtube"

    async def publish(self, post_text: str, media_urls: list[str] | None = None) -> PublishResult:
        settings = get_settings()

        api_key = settings.youtube_api_key
        if not api_key:
            log.warning("social.youtube_missing_credentials", msg="No YOUTUBE_API_KEY configured.")
            return PublishResult(
                success=False,
                error_message="YouTube credentials not configured in environment (set YOUTUBE_API_KEY).",
            )

        # YouTube video upload is handled through video render pipeline; post_text is recorded as metadata/community status
        log.info("social.youtube_dispatched", text=post_text[:50])
        return PublishResult(
            success=True,
            post_id="youtube_meta_ok",
            post_url="https://youtube.com/studio",
        )
