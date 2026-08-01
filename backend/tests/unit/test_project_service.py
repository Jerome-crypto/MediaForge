"""Unit tests for project service."""
from __future__ import annotations

import uuid

import pytest

from app.core.errors import NotFoundError
from app.models.user import UserRole
from app.repositories.project import ProjectRepository
from app.repositories.user import UserRepository
from app.schemas.project import ProjectCreate, ProjectUpdate
from app.services.project import ProjectService
from app.core.security import hash_password
from app.models.project import ProjectStatus


async def test_project_service_lifecycle(db_session) -> None:
    user_repo = UserRepository(db_session)
    user = await user_repo.create(
        name="Owner",
        email="owner@example.com",
        password_hash=hash_password("password123"),
        role=UserRole.CREATOR,
    )
    service = ProjectService(ProjectRepository(db_session))

    created = await service.create_project(
        user.id, ProjectCreate(title="Test", description="desc")
    )
    assert created.title == "Test"

    fetched = await service.get_project(user.id, created.id)
    assert fetched.id == created.id

    updated = await service.update_project(
        user.id, created.id, ProjectUpdate(title="Updated")
    )
    assert updated.title == "Updated"

    archived = await service.archive_project(user.id, created.id)
    assert archived.status == ProjectStatus.ARCHIVED.value


async def test_project_service_not_found(db_session) -> None:
    user_repo = UserRepository(db_session)
    user = await user_repo.create(
        name="Owner",
        email="owner2@example.com",
        password_hash=hash_password("password123"),
        role=UserRole.CREATOR,
    )
    service = ProjectService(ProjectRepository(db_session))

    with pytest.raises(NotFoundError):
        await service.get_project(user.id, uuid.uuid4())
