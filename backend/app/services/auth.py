"""Authentication service."""
from __future__ import annotations

import uuid

from app.core.errors import AuthError, ValidationError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
)
from app.models.user import UserRole
from app.repositories.user import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.user import UserResponse
from app.services.user import UserService


class AuthService:
    def __init__(self, user_repo: UserRepository) -> None:
        self._users = user_repo

    async def register(self, payload: RegisterRequest) -> UserResponse:
        existing = await self._users.get_by_email(payload.email)
        if existing is not None:
            raise ValidationError("email already registered", code="email_taken")

        user = await self._users.create(
            name=payload.name,
            email=payload.email,
            password_hash=hash_password(payload.password),
            role=UserRole.CREATOR,
        )
        return UserService._to_response(user)

    async def login(self, payload: LoginRequest) -> TokenResponse:
        user = await self._users.get_by_email(payload.email)
        if user is None or not verify_password(payload.password, user.password_hash):
            raise AuthError("invalid email or password")

        access = create_access_token(str(user.id))
        refresh = create_refresh_token(str(user.id))

        from datetime import datetime, timezone

        now = datetime.now(timezone.utc)
        expires_in = max(int((access.expires_at - now).total_seconds()), 0)

        return TokenResponse(
            access_token=access.token,
            refresh_token=refresh.token,
            expires_in=expires_in,
        )

    async def get_current_user(self, user_id: uuid.UUID) -> UserResponse:
        user = await self._users.get_by_id(user_id)
        if user is None:
            raise AuthError("user not found")
        return UserService._to_response(user)
