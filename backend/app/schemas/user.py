"""User schemas."""
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import EmailStr, Field

from app.schemas.common import SchemaBase


class UserResponse(SchemaBase):
    id: UUID
    name: str
    email: EmailStr
    role: str
    created_at: datetime


class UserUpdateRequest(SchemaBase):
    name: str | None = Field(None, min_length=1, max_length=255)
    email: EmailStr | None = None


class StorageStatsResponse(SchemaBase):
    used_bytes: int
    used_gb: float
    total_gb: float
    file_count: int
