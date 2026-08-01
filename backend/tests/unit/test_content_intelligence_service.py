"""Unit tests for content intelligence service."""
from __future__ import annotations

import uuid

import pytest

from app.core.errors import NotFoundError
from app.models.asset import AssetType
from app.models.content_intelligence import ContentIntelligence, IntelligenceStatus, Keyword
from app.models.transcript import Transcript, TranscriptStatus
from app.models.user import UserRole
from app.repositories.asset import AssetRepository
from app.repositories.content_intelligence import ContentIntelligenceRepository
from app.repositories.project import ProjectRepository
from app.repositories.user import UserRepository
from app.core.security import hash_password
from app.services.content_intelligence import ContentIntelligenceService


async def test_content_intelligence_service(db_session) -> None:
    user = await UserRepository(db_session).create(
        name="User",
        email="intel@example.com",
        password_hash=hash_password("password123"),
        role=UserRole.CREATOR,
    )
    project = await ProjectRepository(db_session).create(owner_id=user.id, title="Intel")
    asset = await AssetRepository(db_session).create(
        project_id=project.id,
        file_name="a.mp3",
        original_filename="a.mp3",
        file_type=AssetType.AUDIO,
        mime_type="audio/mpeg",
        storage_path="path",
        size=10,
    )
    transcript = Transcript(
        asset_id=asset.id,
        project_id=project.id,
        status=TranscriptStatus.COMPLETED.value,
        progress_percent=100,
    )
    db_session.add(transcript)
    await db_session.flush()

    record = ContentIntelligence(
        asset_id=asset.id,
        project_id=project.id,
        transcript_id=transcript.id,
        summary="Summary",
        status=IntelligenceStatus.COMPLETED.value,
    )
    db_session.add(record)
    await db_session.flush()
    db_session.add(Keyword(content_intelligence_id=record.id, keyword="test", rank=1))
    await db_session.commit()

    service = ContentIntelligenceService(ContentIntelligenceRepository(db_session))
    asset_result = await service.get_for_asset(user.id, asset.id)
    assert asset_result.summary == "Summary"

    project_result = await service.get_for_project(user.id, project.id)
    assert project_result.total == 1


async def test_content_intelligence_not_found(db_session) -> None:
    user = await UserRepository(db_session).create(
        name="User",
        email="nointel@example.com",
        password_hash=hash_password("password123"),
        role=UserRole.CREATOR,
    )
    service = ContentIntelligenceService(ContentIntelligenceRepository(db_session))
    with pytest.raises(NotFoundError):
        await service.get_for_asset(user.id, uuid.uuid4())
