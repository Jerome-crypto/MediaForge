"""Pytest fixtures."""
from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api import deps
from app.core.config import Settings, get_settings
from app.db.base import Base
from app.main import create_app
from app.models.user import User, UserRole
from app.repositories.user import UserRepository
from app.core.security import hash_password

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture
def test_settings() -> Settings:
    return Settings(
        app_env="test",
        database_url=TEST_DATABASE_URL,
        database_url_sync="sqlite:///:memory:",
        jwt_secret="test-secret-key-for-jwt-signing",
        jwt_refresh_secret="test-refresh-secret-key",
        minio_endpoint="localhost:9000",
        minio_public_endpoint="localhost:9000",
        log_json=False,
    )


@pytest.fixture(autouse=True)
def _override_settings(test_settings: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "test")
    get_settings.cache_clear()
    monkeypatch.setattr("app.core.config.get_settings", lambda: test_settings)
    monkeypatch.setattr("app.core.security.get_settings", lambda: test_settings)
    monkeypatch.setattr("app.db.session.get_settings", lambda: test_settings)
    monkeypatch.setattr("app.storage.minio.get_settings", lambda: test_settings)
    monkeypatch.setattr("app.workers.broker.get_settings", lambda: test_settings)


@pytest.fixture
async def db_session(test_settings: Settings) -> AsyncIterator[AsyncSession]:
    engine = create_async_engine(test_settings.database_url, future=True)
    session_factory = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with session_factory() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncIterator[AsyncClient]:
    app = create_app()

    async def _override_session() -> AsyncIterator[AsyncSession]:
        try:
            yield db_session
            await db_session.commit()
        except Exception:
            await db_session.rollback()
            raise

    app.dependency_overrides[deps.get_db_session] = _override_session

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest.fixture
async def test_user(db_session: AsyncSession) -> User:
    repo = UserRepository(db_session)
    user = await repo.create(
        name="Test User",
        email="test@example.com",
        password_hash=hash_password("password123"),
        role=UserRole.CREATOR,
    )
    await db_session.commit()
    return user


@pytest.fixture
async def auth_headers(client: AsyncClient, test_user: User) -> dict[str, str]:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "test@example.com", "password": "password123"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def mock_storage() -> Any:
    with (
        patch("app.services.asset.put_object") as mock_put,
        patch("app.services.asset.signed_url", return_value="https://minio.test/signed"),
    ):
        mock_put.return_value = None
        yield mock_put
