"""Asset schemas."""
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.schemas.common import SchemaBase


class AssetResponse(SchemaBase):
    id: UUID
    project_id: UUID
    file_name: str
    original_filename: str
    file_type: str
    mime_type: str
    size: int
    download_url: str | None = None
    created_at: datetime


class AssetListResponse(SchemaBase):
    items: list[AssetResponse]
    total: int = Field(ge=0)
