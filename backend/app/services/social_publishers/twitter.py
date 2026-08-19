"""Twitter / X API v2 Direct Publishing Integration."""
from __future__ import annotations

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger
from app.services.social_publishers.base import BaseSocialPublisher, PublishResult

log = get_logger("mediaforge.social.twitter")

TWITTER_API_V2_URL = "https://api.twitter.com/2/tweets"


class TwitterPublisher(BaseSocialPublisher):
    platform_name = "twitter"

    async def publish(
        self,
        post_text: str,
        media_urls: list[str] | None = None,
        access_token: str | None = None,
        options: dict | None = None,
    ) -> PublishResult:
        settings = get_settings()

        # Token can be provided via account OAuth token, Bearer token, or User Access Token
        token = access_token or settings.twitter_bearer_token or settings.twitter_access_token
        if not token:
            log.warning("social.twitter_missing_credentials", msg="No TWITTER_BEARER_TOKEN or TWITTER_ACCESS_TOKEN configured.")
            return PublishResult(
                success=False,
                error_message="Twitter/X credentials not configured (connect account via OAuth or set TWITTER_BEARER_TOKEN).",
            )

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }
        payload = {
            "text": post_text,
        }

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(TWITTER_API_V2_URL, json=payload, headers=headers)
                if resp.status_code in (200, 201):
                    data = resp.json()
                    tweet_id = data.get("data", {}).get("id")
                    post_url = f"https://x.com/i/status/{tweet_id}" if tweet_id else None
                    log.info("social.twitter_published", tweet_id=tweet_id)
                    return PublishResult(
                        success=True,
                        post_id=tweet_id,
                        post_url=post_url,
                        raw_response=data,
                    )
                else:
                    err = f"Twitter API error ({resp.status_code}): {resp.text}"
                    log.warning("social.twitter_failed", error=err)
                    return PublishResult(success=False, error_message=err)
        except Exception as exc:
            log.error("social.twitter_exception", error=str(exc))
            return PublishResult(success=False, error_message=str(exc))
