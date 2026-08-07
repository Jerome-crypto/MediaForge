"""Unit tests for auth service including Google OAuth and Password Reset."""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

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


@pytest.mark.asyncio
async def test_google_login(db_session) -> None:
    service = AuthService(UserRepository(db_session))
    with patch("httpx.AsyncClient.get") as mock_get:
        from unittest.mock import MagicMock
        resp = MagicMock()
        resp.status_code = 200
        resp.json.return_value = {"email": "google_user@example.com", "name": "Google User"}
        mock_get.return_value = resp

        tokens = await service.google_login("valid_google_token")
        assert tokens.access_token


@pytest.mark.asyncio
async def test_forgot_and_reset_password(db_session) -> None:
    service = AuthService(UserRepository(db_session))
    await service.register(RegisterRequest(name="Reset User", email="reset@example.com", password="oldpassword123"))

    with patch("app.services.email.EmailService.async_send_password_reset", new_callable=AsyncMock) as mock_send:
        res = await service.forgot_password("reset@example.com")
        assert "sent" in res["message"].lower() or "success" in res["message"].lower()

    # Verify reset token generation & decoding
    from app.core.security import create_password_reset_token
    token = create_password_reset_token("reset@example.com")
    reset_res = await service.reset_password(token, "newpassword123")
    assert "successfully" in reset_res["message"].lower()

    # Verify new password login
    tokens = await service.login(LoginRequest(email="reset@example.com", password="newpassword123"))
    assert tokens.access_token
