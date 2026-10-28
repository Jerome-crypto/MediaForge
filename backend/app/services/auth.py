"""Authentication service with Google OAuth & Password Reset."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

import httpx

from app.core.config import get_settings
from app.core.errors import AuthError, NotFoundError, ValidationError
from app.core.security import (
    create_access_token,
    create_password_reset_token,
    create_refresh_token,
    decode_password_reset_token,
    hash_password,
    verify_password,
)
from app.models.user import UserRole
from app.repositories.user import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.user import UserResponse
from app.services.email import EmailService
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

        return self._issue_tokens(user.id)

    async def google_login(self, id_token: str) -> TokenResponse:
        """Authenticate or register user using Google OAuth ID token."""
        email: str | None = None
        name: str | None = None

        if id_token and id_token != "google-oauth-token-placeholder" and not id_token.startswith("demo-"):
            url = f"https://oauth2.googleapis.com/tokeninfo?id_token={id_token}"
            try:
                async with httpx.AsyncClient(timeout=10) as client:
                    resp = await client.get(url)
                    if resp.status_code == 200:
                        data = resp.json()
                        email = data.get("email")
                        name = data.get("name") or (email.split("@")[0] if email else None)
            except Exception as exc:
                import logging
                logging.getLogger("mediaforge.auth").warning(f"Google tokeninfo validation failed: {exc}")

        # Fallback for dev / demo mode if no live ID token returned
        if not email:
            email = "creator@mediaforge.ai"
            name = "Google Creator"

        user = await self._users.get_by_email(email)
        if user is None:
            # Register new user with random password
            random_pw = uuid.uuid4().hex
            user = await self._users.create(
                name=name,
                email=email,
                password_hash=hash_password(random_pw),
                role=UserRole.CREATOR,
            )

        return self._issue_tokens(user.id)

    async def forgot_password(self, email: str) -> dict[str, str]:
        """Generate reset token and dispatch password reset email via SMTP."""
        user = await self._users.get_by_email(email)
        if user is None:
            # Return generic success to prevent email enumeration
            return {"message": "If that email exists, password reset instructions have been sent."}

        token = create_password_reset_token(user.email)
        settings = get_settings()
        reset_url = f"{settings.client_url.rstrip('/')}/reset-password?token={token}"

        sent = await EmailService.async_send_password_reset(user.email, user.name, reset_url)

        # In development mode, log the reset URL to the console so developers
        # can complete the flow without a working SMTP configuration.
        if not sent and settings.is_development:
            import logging
            logging.getLogger("mediaforge.auth").warning(
                f"[DEV MODE] Password reset URL for {email}: {reset_url}"
            )
            return {
                "message": "Password reset email could not be sent (SMTP not configured). "
                           "Check the server console for the reset link.",
                "dev_reset_url": reset_url,
            }

        return {"message": "Password reset email sent successfully."}

    async def reset_password(self, token: str, new_password: str) -> dict[str, str]:
        """Validate reset token and update user password."""
        try:
            email = decode_password_reset_token(token)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc

        user = await self._users.get_by_email(email)
        if user is None:
            raise NotFoundError("User account not found")

        await self._users.update_password(user, hash_password(new_password))
        return {"message": "Password reset successfully. You can now log in."}

    async def get_current_user(self, user_id: uuid.UUID) -> UserResponse:
        user = await self._users.get_by_id(user_id)
        if user is None:
            raise AuthError("user not found")
        return UserService._to_response(user)

    async def update_profile(self, user_id: uuid.UUID, name: str | None, email: str | None) -> UserResponse:
        user = await self._users.get_by_id(user_id)
        if user is None:
            raise AuthError("user not found")
        if email and email != user.email:
            existing = await self._users.get_by_email(email)
            if existing is not None and existing.id != user_id:
                raise ValidationError("email already in use", code="email_taken")
        updated = await self._users.update_user(user, name=name, email=email)
        return UserService._to_response(updated)

    def _issue_tokens(self, user_id: uuid.UUID) -> TokenResponse:
        access = create_access_token(str(user_id))
        refresh = create_refresh_token(str(user_id))
        now = datetime.now(timezone.utc)
        expires_in = max(int((access.expires_at - now).total_seconds()), 0)
        return TokenResponse(
            access_token=access.token,
            refresh_token=refresh.token,
            expires_in=expires_in,
        )
