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
    ) -> SocialAccount:
        account = SocialAccount(
            user_id=user_id,
            platform=platform.lower(),
            account_name=account_name,
            handle=handle if handle.startswith("@") else f"@{handle}",
            status=AccountStatus.CONNECTED.value,
            avatar_url=avatar_url,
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
        post_url: str,
    ) -> SocialPublication:
        pub = SocialPublication(
            project_id=project_id,
            content_id=content_id,
            social_account_id=social_account_id,
            platform=platform,
            post_text=post_text,
            post_url=post_url,
            status=PublicationStatus.PUBLISHED.value,
        )
        self._session.add(pub)
        await self._session.flush()
        await self._session.refresh(pub)
        return pub

    async def list_publications_for_project(self, project_id: uuid.UUID) -> list[SocialPublication]:
        stmt = (
            select(SocialPublication)
            .where(SocialPublication.project_id == project_id)
            .order_by(SocialPublication.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())
