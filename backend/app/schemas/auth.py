"""Authentication schemas."""
from __future__ import annotations

from pydantic import EmailStr, Field

from app.schemas.common import SchemaBase
from app.schemas.user import UserResponse


class RegisterRequest(SchemaBase):
    name: str = Field(min_length=1, max_length=255)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(SchemaBase):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class GoogleAuthRequest(SchemaBase):
    id_token: str = Field(description="Google OAuth ID Token or Access Token")


class ForgotPasswordRequest(SchemaBase):
    email: EmailStr


class ResetPasswordRequest(SchemaBase):
    token: str
    new_password: str = Field(min_length=8, max_length=128)


class TokenResponse(SchemaBase):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class AuthMeResponse(UserResponse):
    pass
