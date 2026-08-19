"""LinkedIn UGC Posts API Direct Publishing Integration."""
from __future__ import annotations

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger
from app.services.social_publishers.base import BaseSocialPublisher, PublishResult

log = get_logger("mediaforge.social.linkedin")

LINKEDIN_UGC_POSTS_URL = "https://api.linkedin.com/v2/ugcPosts"


class LinkedInPublisher(BaseSocialPublisher):
    platform_name = "linkedin"

    async def publish(
        self,
        post_text: str,
        media_urls: list[str] | None = None,
        access_token: str | None = None,
        options: dict | None = None,
    ) -> PublishResult:
        settings = get_settings()
        options = options or {}

        token = access_token or settings.linkedin_access_token
        author_urn = options.get("author_urn") or settings.linkedin_author_urn

        if not token:
            log.warning("social.linkedin_missing_credentials", msg="No LINKEDIN_ACCESS_TOKEN configured.")
            return PublishResult(
                success=False,
                error_message="LinkedIn credentials not configured (connect account via OAuth or set LINKEDIN_ACCESS_TOKEN).",
            )

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "X-Restli-Protocol-Version": "2.0.0",
        }

        # If author URN is not specified, default to a standard member or organization urn
        author = author_urn if author_urn else "urn:li:person:me"

        payload = {
            "author": author,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {
                        "text": post_text,
                    },
                    "shareMediaCategory": "NONE",
                }
            },
            "visibility": {
                "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
            }
        }

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(LINKEDIN_UGC_POSTS_URL, json=payload, headers=headers)
                if resp.status_code in (200, 201):
                    data = resp.json()
                    ugc_id = data.get("id") or resp.headers.get("x-restli-id", "")
                    post_url = f"https://www.linkedin.com/feed/update/{ugc_id}" if ugc_id else "https://www.linkedin.com/feed/"
                    log.info("social.linkedin_published", id=ugc_id)
                    return PublishResult(
                        success=True,
                        post_id=ugc_id,
                        post_url=post_url,
                        raw_response=data,
                    )
                else:
                    err = f"LinkedIn API error ({resp.status_code}): {resp.text}"
                    log.warning("social.linkedin_failed", error=err)
                    return PublishResult(success=False, error_message=err)
        except Exception as exc:
            log.error("social.linkedin_exception", error=str(exc))
            return PublishResult(success=False, error_message=str(exc))
