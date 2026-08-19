"""Social accounts and publication repository."""
from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.social_account import AccountStatus, PublicationStatus, SocialAccount, SocialPublication


class SocialRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_for_user(self, user_id: uuid.UUID) -> list[SocialAccount]:
        stmt = (
            select(SocialAccount)
            .where(SocialAccount.user_id == user_id, SocialAccount.status != AccountStatus.DISCONNECTED.value)
            .order_by(SocialAccount.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_id(self, account_id: uuid.UUID, user_id: uuid.UUID) -> SocialAccount | None:
        stmt = select(SocialAccount).where(
            SocialAccount.id == account_id, SocialAccount.user_id == user_id
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_account(
        self,
        *,
        user_id: uuid.UUID,
        platform: str,
        account_name: str,
        handle: str,
        avatar_url: str | None = None,
        access_token: str | None = None,
    ) -> SocialAccount:
        plat_lower = platform.lower()
        stmt = select(SocialAccount).where(
            SocialAccount.user_id == user_id,
            SocialAccount.platform == plat_lower,
        )
        existing = (await self._session.execute(stmt)).scalar_one_or_none()
        if existing is not None:
            existing.account_name = account_name
            existing.handle = handle if handle.startswith("@") else f"@{handle}"
            existing.status = AccountStatus.CONNECTED.value
            if avatar_url:
                existing.avatar_url = avatar_url
            if access_token:
                existing.access_token = access_token
            await self._session.flush()
            await self._session.refresh(existing)
            return existing

        account = SocialAccount(
            user_id=user_id,
            platform=plat_lower,
            account_name=account_name,
            handle=handle if handle.startswith("@") else f"@{handle}",
            status=AccountStatus.CONNECTED.value,
            avatar_url=avatar_url,
            access_token=access_token,
        )
        self._session.add(account)
        await self._session.flush()
        await self._session.refresh(account)
        return account

    async def delete_account(self, account: SocialAccount) -> None:
        account.status = AccountStatus.DISCONNECTED.value
        await self._session.flush()

    async def create_publication(
        self,
        *,
        project_id: uuid.UUID,
        content_id: uuid.UUID | None,
        social_account_id: uuid.UUID,
        platform: str,
        post_text: str,
        post_url: str | None = None,
        status: str = PublicationStatus.PUBLISHED.value,
        scheduled_at: datetime | None = None,
    ) -> SocialPublication:
        pub = SocialPublication(
            project_id=project_id,
            content_id=content_id,
            social_account_id=social_account_id,
            platform=platform,
            post_text=post_text,
            post_url=post_url,
            status=status,
            scheduled_at=scheduled_at,
        )
        self._session.add(pub)
        await self._session.flush()
        await self._session.refresh(pub)
        return pub

    async def get_publication_by_id(self, publication_id: uuid.UUID) -> SocialPublication | None:
        stmt = select(SocialPublication).where(SocialPublication.id == publication_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_publication_by_id_for_user(self, publication_id: uuid.UUID, user_id: uuid.UUID) -> SocialPublication | None:
        from app.models.project import Project
        stmt = (
            select(SocialPublication)
            .join(Project, SocialPublication.project_id == Project.id)
            .where(SocialPublication.id == publication_id, Project.owner_id == user_id)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_publications_for_project(self, project_id: uuid.UUID) -> list[SocialPublication]:
        stmt = (
            select(SocialPublication)
            .where(SocialPublication.project_id == project_id)
            .order_by(SocialPublication.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def list_due_scheduled_publications(self) -> list[SocialPublication]:
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        stmt = (
            select(SocialPublication)
            .where(
                SocialPublication.status == PublicationStatus.SCHEDULED.value,
                SocialPublication.scheduled_at <= now,
            )
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def list_user_queue(self, user_id: uuid.UUID) -> list[SocialPublication]:
        from app.models.project import Project
        stmt = (
            select(SocialPublication)
            .join(Project, SocialPublication.project_id == Project.id)
            .where(
                Project.owner_id == user_id,
                SocialPublication.status == PublicationStatus.SCHEDULED.value,
            )
            .order_by(SocialPublication.scheduled_at.asc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def cancel_publication(self, publication: SocialPublication) -> None:
        await self._session.delete(publication)
        await self._session.flush()
