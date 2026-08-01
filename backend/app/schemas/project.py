"""Project schemas."""
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.models.project import ProjectStatus
from app.schemas.common import PaginatedResponse, SchemaBase


class ProjectCreate(SchemaBase):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=5000)


class ProjectUpdate(SchemaBase):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=5000)
    status: ProjectStatus | None = None


class ProjectResponse(SchemaBase):
    id: UUID
    owner_id: UUID
    title: str
    description: str | None
    status: str
    created_at: datetime
    updated_at: datetime


class ProjectListResponse(PaginatedResponse[ProjectResponse]):
    pass
