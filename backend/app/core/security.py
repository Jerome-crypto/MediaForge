"""Password hashing and JWT helpers.

Argon2 for password storage. Access/refresh tokens use HS256 by default and
carry `sub`, `type`, and `exp` claims. Token rotation is enforced by the
auth module on every refresh.
"""
from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from jose import JWTError, jwt

from app.core.config import get_settings


# --- Password hashing ---------------------------------------------------------

_hasher = PasswordHasher()


def hash_password(plain: str) -> str:
    return _hasher.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return _hasher.verify(hashed, plain)
    except VerifyMismatchError:
        return False
    except Exception:
        return False


# --- Tokens -------------------------------------------------------------------

TokenType = Literal["access", "refresh"]


@dataclass(slots=True)
class IssuedToken:
    token: str
    expires_at: datetime
    token_type: TokenType


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _encode(
    *,
    subject: str,
    token_type: TokenType,
    expires_delta: timedelta,
    secret: str,
    extra: dict[str, Any] | None = None,
) -> IssuedToken:
    settings = get_settings()
    now = _now_utc()
    exp = now + expires_delta
    payload: dict[str, Any] = {
        "sub": subject,
        "type": token_type,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
        "jti": secrets.token_urlsafe(16),
    }
    if extra:
        payload.update(extra)
    token = jwt.encode(payload, secret, algorithm=settings.jwt_algorithm)
    return IssuedToken(token=token, expires_at=exp, token_type=token_type)


def create_access_token(subject: str, extra: dict[str, Any] | None = None) -> IssuedToken:
    settings = get_settings()
    delta = _parse_timedelta(settings.jwt_expires_in)
    return _encode(
        subject=subject,
        token_type="access",
        expires_delta=delta,
        secret=settings.jwt_secret,
        extra=extra,
    )


def create_refresh_token(subject: str, extra: dict[str, Any] | None = None) -> IssuedToken:
    settings = get_settings()
    delta = _parse_timedelta(settings.jwt_refresh_expires_in)
    return _encode(
        subject=subject,
        token_type="refresh",
        expires_delta=delta,
        secret=settings.jwt_refresh_secret,
        extra=extra,
    )


def decode_token(token: str, *, expected_type: TokenType) -> dict[str, Any]:
    settings = get_settings()
    secret = settings.jwt_secret if expected_type == "access" else settings.jwt_refresh_secret
    try:
        payload = jwt.decode(token, secret, algorithms=[settings.jwt_algorithm])
    except JWTError as exc:
        raise ValueError(f"invalid token: {exc}") from exc
    if payload.get("type") != expected_type:
        raise ValueError(f"expected {expected_type} token, got {payload.get('type')}")
    return payload


def create_password_reset_token(email: str) -> str:
    settings = get_settings()
    now = _now_utc()
    exp = now + timedelta(hours=1)
    payload = {
        "sub": email,
        "type": "reset",
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_password_reset_token(token: str) -> str:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except JWTError as exc:
        raise ValueError(f"invalid or expired reset token: {exc}") from exc
    if payload.get("type") != "reset":
        raise ValueError("token is not a password reset token")
    email = payload.get("sub")
    if not email:
        raise ValueError("invalid reset payload")
    return email


# --- Helpers ------------------------------------------------------------------

def _parse_timedelta(value: str) -> timedelta:
    """Parse strings like ``15m``, ``7d``, ``1h`` into timedeltas."""
    if not value:
        return timedelta(minutes=15)
    unit = value[-1]
    try:
        n = int(value[:-1])
    except ValueError:
        return timedelta(minutes=15)
    if unit == "s":
        return timedelta(seconds=n)
    if unit == "m":
        return timedelta(minutes=n)
    if unit == "h":
        return timedelta(hours=n)
    if unit == "d":
        return timedelta(days=n)
    return timedelta(minutes=15)