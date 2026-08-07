"""Asset repository."""
from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.asset import Asset, AssetType


class AssetRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, asset_id: uuid.UUID) -> Asset | None:
        return await self._session.get(Asset, asset_id)

    async def get_by_id_for_owner(
        self, asset_id: uuid.UUID, owner_id: uuid.UUID
    ) -> Asset | None:
        from app.models.project import Project

        stmt = (
            select(Asset)
            .join(Project, Asset.project_id == Project.id)
            .where(Asset.id == asset_id, Project.owner_id == owner_id)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_for_project(
        self, project_id: uuid.UUID, owner_id: uuid.UUID
    ) -> list[Asset]:
        from app.models.project import Project

        stmt = (
            select(Asset)
            .join(Project, Asset.project_id == Project.id)
            .where(Asset.project_id == project_id, Project.owner_id == owner_id)
            .order_by(Asset.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def count_for_project(self, project_id: uuid.UUID, owner_id: uuid.UUID) -> int:
        from app.models.project import Project

        stmt = (
            select(func.count())
            .select_from(Asset)
            .join(Project, Asset.project_id == Project.id)
            .where(Asset.project_id == project_id, Project.owner_id == owner_id)
        )
        return int((await self._session.execute(stmt)).scalar_one())

    async def create(
        self,
        *,
        project_id: uuid.UUID,
        file_name: str,
        original_filename: str,
        file_type: AssetType,
        mime_type: str,
        storage_path: str,
        size: int,
    ) -> Asset:
        asset = Asset(
            project_id=project_id,
            file_name=file_name,
            original_filename=original_filename,
            file_type=file_type.value,
            mime_type=mime_type,
            storage_path=storage_path,
            size=size,
        )
        self._session.add(asset)
        await self._session.flush()
        await self._session.refresh(asset)
        return asset

    async def delete(self, asset: Asset) -> None:
        await self._session.delete(asset)
        await self._session.flush()

    async def get_user_storage_stats(self, owner_id: uuid.UUID) -> dict[str, int]:
        from app.models.project import Project

        stmt = (
            select(
                func.coalesce(func.sum(Asset.size), 0).label("total_bytes"),
                func.count(Asset.id).label("total_files"),
            )
            .select_from(Asset)
            .join(Project, Asset.project_id == Project.id)
            .where(Project.owner_id == owner_id)
        )
        row = (await self._session.execute(stmt)).one()
        return {"used_bytes": int(row.total_bytes), "file_count": int(row.total_files)}
