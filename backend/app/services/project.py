"""Project service."""
from __future__ import annotations

import uuid

from app.core.errors import NotFoundError, ValidationError
from app.models.project import Project, ProjectStatus
from app.repositories.project import ProjectRepository
from app.schemas.project import (
    ProjectCreate,
    ProjectListResponse,
    ProjectResponse,
    ProjectUpdate,
)


class ProjectService:
    def __init__(self, project_repo: ProjectRepository) -> None:
        self._projects = project_repo

    async def create_project(
        self, owner_id: uuid.UUID, payload: ProjectCreate
    ) -> ProjectResponse:
        project = await self._projects.create(
            owner_id=owner_id,
            title=payload.title,
            description=payload.description,
        )
        return self._to_response(project)

    async def get_project(self, owner_id: uuid.UUID, project_id: uuid.UUID) -> ProjectResponse:
        project = await self._require_owned(project_id, owner_id)
        return self._to_response(project)

    async def list_projects(
        self,
        owner_id: uuid.UUID,
        *,
        status: ProjectStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> ProjectListResponse:
        items, total = await self._projects.list_for_owner(
            owner_id, status=status, limit=limit, offset=offset
        )
        return ProjectListResponse(
            items=[self._to_response(p) for p in items],
            total=total,
            limit=limit,
            offset=offset,
        )

    async def update_project(
        self, owner_id: uuid.UUID, project_id: uuid.UUID, payload: ProjectUpdate
    ) -> ProjectResponse:
        project = await self._require_owned(project_id, owner_id)
        data = payload.model_dump(exclude_unset=True)
        if not data:
            raise ValidationError("no fields to update")

        if "title" in data and data["title"] is not None:
            project.title = data["title"]
        if "description" in data:
            project.description = data["description"]
        if "status" in data and data["status"] is not None:
            project.status = data["status"].value

        updated = await self._projects.update(project)
        return self._to_response(updated)

    async def archive_project(
        self, owner_id: uuid.UUID, project_id: uuid.UUID
    ) -> ProjectResponse:
        return await self.update_project(
            owner_id,
            project_id,
            ProjectUpdate(status=ProjectStatus.ARCHIVED),
        )

    async def _require_owned(
        self, project_id: uuid.UUID, owner_id: uuid.UUID
    ) -> Project:
        project = await self._projects.get_by_id_for_owner(project_id, owner_id)
        if project is None:
            raise NotFoundError("project not found")
        return project

    @staticmethod
    def _to_response(project: Project) -> ProjectResponse:
        return ProjectResponse(
            id=project.id,
            owner_id=project.owner_id,
            title=project.title,
            description=project.description,
            status=project.status,
            created_at=project.created_at,
            updated_at=project.updated_at,
        )
