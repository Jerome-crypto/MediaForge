"""Unit tests for security helpers."""
from __future__ import annotations

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_hash_and_verify_password() -> None:
    hashed = hash_password("my-secure-password")
    assert hashed != "my-secure-password"
    assert verify_password("my-secure-password", hashed)
    assert not verify_password("wrong-password", hashed)


def test_access_token_roundtrip() -> None:
    issued = create_access_token("user-123")
    payload = decode_token(issued.token, expected_type="access")
    assert payload["sub"] == "user-123"
    assert payload["type"] == "access"


def test_refresh_token_roundtrip() -> None:
    issued = create_refresh_token("user-456")
    payload = decode_token(issued.token, expected_type="refresh")
    assert payload["sub"] == "user-456"
    assert payload["type"] == "refresh"


def test_wrong_token_type_raises() -> None:
    access = create_access_token("user-123")
    try:
        decode_token(access.token, expected_type="refresh")
        raised = False
    except ValueError:
        raised = True
    assert raised
