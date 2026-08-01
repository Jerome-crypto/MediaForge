"""Transcript repository."""
from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from app.models.transcript import Transcript, TranscriptStatus


class TranscriptRepository:
    def __init__(self, session: AsyncSession | Session) -> None:
        self._session = session

    async def get_by_id(self, transcript_id: uuid.UUID) -> Transcript | None:
        return await self._session.get(Transcript, transcript_id)

    def get_by_id_sync(self, transcript_id: uuid.UUID) -> Transcript | None:
        return self._session.get(Transcript, transcript_id)

    async def get_by_id_for_owner(
        self, transcript_id: uuid.UUID, owner_id: uuid.UUID
    ) -> Transcript | None:
        from app.models.project import Project

        stmt = (
            select(Transcript)
            .join(Project, Transcript.project_id == Project.id)
            .where(Transcript.id == transcript_id, Project.owner_id == owner_id)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_asset_for_owner(
        self, asset_id: uuid.UUID, owner_id: uuid.UUID
    ) -> Transcript | None:
        from app.models.project import Project

        stmt = (
            select(Transcript)
            .join(Project, Transcript.project_id == Project.id)
            .where(Transcript.asset_id == asset_id, Project.owner_id == owner_id)
            .order_by(Transcript.created_at.desc())
            .limit(1)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_for_project(
        self, project_id: uuid.UUID, owner_id: uuid.UUID
    ) -> list[Transcript]:
        from app.models.project import Project

        stmt = (
            select(Transcript)
            .join(Project, Transcript.project_id == Project.id)
            .where(Transcript.project_id == project_id, Project.owner_id == owner_id)
            .order_by(Transcript.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def list_for_asset(self, asset_id: uuid.UUID, owner_id: uuid.UUID) -> list[Transcript]:
        from app.models.project import Project

        stmt = (
            select(Transcript)
            .join(Project, Transcript.project_id == Project.id)
            .where(Transcript.asset_id == asset_id, Project.owner_id == owner_id)
            .order_by(Transcript.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def create_for_asset(
        self, *, asset_id: uuid.UUID, project_id: uuid.UUID
    ) -> Transcript:
        transcript = Transcript(
            asset_id=asset_id,
            project_id=project_id,
            status=TranscriptStatus.PENDING.value,
            progress_percent=0,
        )
        self._session.add(transcript)
        await self._session.flush()
        await self._session.refresh(transcript)
        return transcript

    def create_for_asset_sync(self, *, asset_id: uuid.UUID, project_id: uuid.UUID) -> Transcript:
        transcript = Transcript(
            asset_id=asset_id,
            project_id=project_id,
            status=TranscriptStatus.PENDING.value,
            progress_percent=0,
        )
        self._session.add(transcript)
        self._session.flush()
        self._session.refresh(transcript)
        return transcript

    def get_by_asset_sync(self, asset_id: uuid.UUID) -> Transcript | None:
        stmt = (
            select(Transcript)
            .where(Transcript.asset_id == asset_id)
            .order_by(Transcript.created_at.desc())
            .limit(1)
        )
        return self._session.execute(stmt).scalar_one_or_none()

    async def delete(self, transcript: Transcript) -> None:
        await self._session.delete(transcript)
        await self._session.flush()

    def update_sync(self, transcript: Transcript) -> Transcript:
        self._session.flush()
        self._session.refresh(transcript)
        return transcript
