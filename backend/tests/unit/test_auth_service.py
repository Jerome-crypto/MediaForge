"""Unit tests for auth service."""
from __future__ import annotations

import pytest

from app.core.errors import AuthError, ValidationError
from app.repositories.user import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest
from app.services.auth import AuthService


async def test_auth_service_register_and_login(db_session) -> None:
    service = AuthService(UserRepository(db_session))

    user = await service.register(
        RegisterRequest(name="Dev", email="dev@example.com", password="password123")
    )
    assert user.email == "dev@example.com"

    tokens = await service.login(
        LoginRequest(email="dev@example.com", password="password123")
    )
    assert tokens.access_token
    assert tokens.refresh_token


async def test_auth_service_duplicate_email(db_session) -> None:
    service = AuthService(UserRepository(db_session))
    payload = RegisterRequest(name="Dev", email="dup@example.com", password="password123")
    await service.register(payload)

    with pytest.raises(ValidationError):
        await service.register(payload)


async def test_auth_service_bad_login(db_session) -> None:
    service = AuthService(UserRepository(db_session))
    await service.register(
        RegisterRequest(name="Dev", email="bad@example.com", password="password123")
    )

    with pytest.raises(AuthError):
        await service.login(LoginRequest(email="bad@example.com", password="wrong"))
