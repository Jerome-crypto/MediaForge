"""User service."""
from __future__ import annotations

import uuid

from app.core.errors import NotFoundError
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import UserResponse


class UserService:
    def __init__(self, user_repo: UserRepository) -> None:
        self._users = user_repo

    async def get_user(self, user_id: uuid.UUID) -> UserResponse:
        user = await self._users.get_by_id(user_id)
        if user is None:
            raise NotFoundError("user not found")
        return self._to_response(user)

    @staticmethod
    def _to_response(user: User) -> UserResponse:
        return UserResponse(
            id=user.id,
            name=user.name,
            email=user.email,
            role=user.role,
            created_at=user.created_at,
        )
