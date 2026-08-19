"""Meta (Facebook & Instagram) Graph API Direct Publishing Integration."""
from __future__ import annotations

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger
from app.services.social_publishers.base import BaseSocialPublisher, PublishResult

log = get_logger("mediaforge.social.meta")

GRAPH_API_BASE = "https://graph.facebook.com/v19.0"


class FacebookPublisher(BaseSocialPublisher):
    platform_name = "facebook"

    async def publish(
        self,
        post_text: str,
        media_urls: list[str] | None = None,
        access_token: str | None = None,
        options: dict | None = None,
    ) -> PublishResult:
        settings = get_settings()
        options = options or {}

        page_id = options.get("page_id") or settings.facebook_page_id
        page_token = access_token or settings.facebook_page_access_token

        if not page_token:
            log.warning("social.facebook_missing_credentials", msg="No FACEBOOK_PAGE_ACCESS_TOKEN configured.")
            return PublishResult(
                success=False,
                error_message="Facebook credentials not configured (connect account via OAuth or set FACEBOOK_PAGE_ACCESS_TOKEN).",
            )

        target = page_id if page_id else "me"
        url = f"{GRAPH_API_BASE}/{target}/feed"
        payload = {
            "message": post_text,
            "access_token": page_token,
        }

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(url, data=payload)
                if resp.status_code in (200, 201):
                    data = resp.json()
                    post_id = data.get("id")
                    post_url = f"https://www.facebook.com/{post_id}" if post_id else None
                    log.info("social.facebook_published", post_id=post_id)
                    return PublishResult(
                        success=True,
                        post_id=post_id,
                        post_url=post_url,
                        raw_response=data,
                    )
                else:
                    err = f"Facebook Graph API error ({resp.status_code}): {resp.text}"
                    log.warning("social.facebook_failed", error=err)
                    return PublishResult(success=False, error_message=err)
        except Exception as exc:
            log.error("social.facebook_exception", error=str(exc))
            return PublishResult(success=False, error_message=str(exc))


class InstagramPublisher(BaseSocialPublisher):
    platform_name = "instagram"

    async def publish(
        self,
        post_text: str,
        media_urls: list[str] | None = None,
        access_token: str | None = None,
        options: dict | None = None,
    ) -> PublishResult:
        settings = get_settings()
        options = options or {}

        ig_account_id = options.get("ig_account_id") or settings.instagram_account_id
        token = access_token or settings.facebook_page_access_token

        if not ig_account_id or not token:
            log.warning("social.instagram_missing_credentials", msg="No INSTAGRAM_ACCOUNT_ID or FACEBOOK_PAGE_ACCESS_TOKEN configured.")
            return PublishResult(
                success=False,
                error_message="Instagram credentials not configured (connect account via OAuth or set INSTAGRAM_ACCOUNT_ID).",
            )

        # Instagram requires a media container (image_url or video_url)
        media_url = media_urls[0] if media_urls else None
        if not media_url:
            return PublishResult(
                success=False,
                error_message="Instagram posts require an image or video media URL.",
            )

        try:
            async with httpx.AsyncClient(timeout=45) as client:
                # 1. Create media container
                container_url = f"{GRAPH_API_BASE}/{ig_account_id}/media"
                payload = {
                    "image_url": media_url,
                    "caption": post_text,
                    "access_token": token,
                }
                c_resp = await client.post(container_url, data=payload)
                if c_resp.status_code not in (200, 201):
                    return PublishResult(success=False, error_message=f"Instagram media creation failed: {c_resp.text}")
                container_id = c_resp.json().get("id")

                # 2. Publish media container
                publish_url = f"{GRAPH_API_BASE}/{ig_account_id}/media_publish"
                p_resp = await client.post(publish_url, data={"creation_id": container_id, "access_token": token})
                if p_resp.status_code in (200, 201):
                    p_data = p_resp.json()
                    ig_post_id = p_data.get("id")
                    return PublishResult(
                        success=True,
                        post_id=ig_post_id,
                        post_url=f"https://www.instagram.com/p/{ig_post_id}/" if ig_post_id else None,
                        raw_response=p_data,
                    )
                else:
                    return PublishResult(success=False, error_message=f"Instagram publish failed: {p_resp.text}")
        except Exception as exc:
            log.error("social.instagram_exception", error=str(exc))
            return PublishResult(success=False, error_message=str(exc))
