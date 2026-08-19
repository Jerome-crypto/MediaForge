"""Base class and schemas for social media platform publishers."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class PublishResult:
    success: bool
    post_id: str | None = None
    post_url: str | None = None
    error_message: str | None = None
    raw_response: dict[str, Any] | None = None


class BaseSocialPublisher:
    platform_name: str = "base"

    async def publish(
        self,
        post_text: str,
        media_urls: list[str] | None = None,
        access_token: str | None = None,
        options: dict[str, Any] | None = None,
    ) -> PublishResult:
        raise NotImplementedError
