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


class PresignedUploadRequest(SchemaBase):
    project_id: UUID
    filename: str
    content_type: str = "application/octet-stream"
    size_bytes: int = Field(ge=1)


class PresignedUploadResponse(SchemaBase):
    asset_id: UUID
    project_id: UUID
    storage_path: str
    upload_url: str
    http_method: str = "PUT"
    headers: dict[str, str] = Field(default_factory=dict)


class ConfirmUploadRequest(SchemaBase):
    asset_id: UUID
    project_id: UUID
    file_name: str
    original_filename: str
    mime_type: str
    storage_path: str
    size: int

