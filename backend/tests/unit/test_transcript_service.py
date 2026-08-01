"""Unit tests for transcript service."""
from __future__ import annotations

import uuid

import pytest

from app.core.errors import NotFoundError
from app.models.asset import AssetType
from app.models.transcript import Transcript, TranscriptStatus
from app.models.user import UserRole
from app.repositories.project import ProjectRepository
from app.repositories.transcript import TranscriptRepository
from app.repositories.user import UserRepository
from app.core.security import hash_password
from app.services.transcript import TranscriptService


async def test_transcript_service_crud(db_session) -> None:
    user = await UserRepository(db_session).create(
        name="User",
        email="transcript@example.com",
        password_hash=hash_password("password123"),
        role=UserRole.CREATOR,
    )
    project = await ProjectRepository(db_session).create(owner_id=user.id, title="T")
    transcript = Transcript(
        asset_id=uuid.uuid4(),
        project_id=project.id,
        content="sample",
        status=TranscriptStatus.COMPLETED.value,
        progress_percent=100,
    )
    db_session.add(transcript)
    await db_session.commit()
    await db_session.refresh(transcript)

    service = TranscriptService(TranscriptRepository(db_session))
    result = await service.get_transcript(user.id, transcript.id)
    assert result.content == "sample"

    listed = await service.list_for_project(user.id, project.id)
    assert listed.total == 1

    await service.delete_transcript(user.id, transcript.id)
    with pytest.raises(NotFoundError):
        await service.get_transcript(user.id, transcript.id)


async def test_transcript_service_not_found(db_session) -> None:
    user = await UserRepository(db_session).create(
        name="User",
        email="missing@example.com",
        password_hash=hash_password("password123"),
        role=UserRole.CREATOR,
    )
    service = TranscriptService(TranscriptRepository(db_session))
    with pytest.raises(NotFoundError):
        await service.get_transcript(user.id, uuid.uuid4())
