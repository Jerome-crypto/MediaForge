"""Project repository."""
from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project, ProjectStatus


class ProjectRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, project_id: uuid.UUID) -> Project | None:
        return await self._session.get(Project, project_id)

    async def get_by_id_for_owner(
        self, project_id: uuid.UUID, owner_id: uuid.UUID
    ) -> Project | None:
        stmt = select(Project).where(Project.id == project_id, Project.owner_id == owner_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_for_owner(
        self,
        owner_id: uuid.UUID,
        *,
        status: ProjectStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Project], int]:
        filters = [Project.owner_id == owner_id]
        if status is not None:
            filters.append(Project.status == status.value)

        count_stmt = select(func.count()).select_from(Project).where(*filters)
        total = int((await self._session.execute(count_stmt)).scalar_one())

        stmt = (
            select(Project)
            .where(*filters)
            .order_by(Project.updated_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all()), total

    async def create(
        self,
        *,
        owner_id: uuid.UUID,
        title: str,
        description: str | None = None,
    ) -> Project:
        project = Project(owner_id=owner_id, title=title, description=description)
        self._session.add(project)
        await self._session.flush()
        await self._session.refresh(project)
        return project

    async def update(self, project: Project) -> Project:
        await self._session.flush()
        await self._session.refresh(project)
        return project
