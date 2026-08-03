"""Social accounts and publishing Pydantic schemas."""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from pydantic import Field

from app.schemas.common import SchemaBase


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SocialAccountResponse(SchemaBase):
    id: UUID
    user_id: UUID
    platform: str
    account_name: str
    handle: str
    status: str
    avatar_url: str | None = None
    created_at: datetime = Field(default_factory=_utcnow)


class SocialAccountListResponse(SchemaBase):
    items: list[SocialAccountResponse]
    total: int = Field(ge=0)


class ConnectAccountRequest(SchemaBase):
    platform: str = Field(description="facebook, linkedin, twitter, instagram, youtube")
    handle: str = Field(description="Social handle, e.g. @hope_foundation")
    account_name: str | None = Field(default=None, description="Display name for account")


class PublishPostRequest(SchemaBase):
    project_id: UUID
    content_id: UUID | None = None
    account_ids: list[UUID] = Field(min_length=1, description="List of target account IDs to publish or schedule for")
    post_text: str = Field(description="Text body of the post")
    media_url: str | None = Field(default=None, description="Optional video or image attachment URL")
    scheduled_at: datetime | None = Field(default=None, description="Optional future ISO datetime to schedule publication")


class SocialPublicationResponse(SchemaBase):
    id: UUID
    project_id: UUID
    content_id: UUID | None = None
    social_account_id: UUID
    platform: str
    post_text: str
    post_url: str | None = None
    status: str
    scheduled_at: datetime | None = None
    published_at: datetime = Field(default_factory=_utcnow)


class PublishPostResponse(SchemaBase):
    publications: list[SocialPublicationResponse]
    total_published: int
