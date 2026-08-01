"""Unit tests for knowledge application service."""
from __future__ import annotations

import uuid
from unittest.mock import MagicMock

import pytest

from app.ai.knowledge.schemas import KnowledgeEntity, KnowledgeProfile, KnowledgeTopic
from app.core.errors import NotFoundError, ValidationError
from app.models.asset import AssetType
from app.models.knowledge import (
    AudienceProfile,
    ContentIntentRecord,
    KnowledgeKeyword,
    KnowledgeRecord,
    KnowledgeStatus,
    KnowledgeTopic as KnowledgeTopicModel,
)
from app.models.transcript import Transcript, TranscriptStatus
from app.repositories.asset import AssetRepository
from app.repositories.knowledge import KnowledgeRepository
from app.repositories.project import ProjectRepository
from app.repositories.transcript import TranscriptRepository
from app.services.knowledge import KnowledgeService


async def _seed(db_session, test_user):
    project = await ProjectRepository(db_session).create(
        owner_id=test_user.id, title="Knowledge"
    )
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
        content="Transcript about business growth.",
        status=TranscriptStatus.COMPLETED.value,
        progress_percent=100,
    )
    db_session.add(transcript)
    await db_session.flush()

    record = KnowledgeRecord(
        asset_id=asset.id,
        project_id=project.id,
        transcript_id=transcript.id,
        short_summary="Old short.",
        medium_summary="Old medium.",
        detailed_summary="Old detailed.",
        sentiment="neutral",
        content_type="podcast",
        status=KnowledgeStatus.COMPLETED.value,
        progress_percent=100,
    )
    db_session.add(record)
    await db_session.flush()
    db_session.add(AudienceProfile(knowledge_record_id=record.id, audience_type="business"))
    db_session.add(ContentIntentRecord(knowledge_record_id=record.id, primary_intent="educate"))
    db_session.add(KnowledgeKeyword(knowledge_record_id=record.id, keyword="growth", rank=1))
    db_session.add(
        KnowledgeTopicModel(knowledge_record_id=record.id, topic="Business", is_primary=True)
    )
    await db_session.commit()
    return record, transcript


async def test_knowledge_service_get_and_list(db_session, test_user) -> None:
    record, _ = await _seed(db_session, test_user)
    service = KnowledgeService(
        KnowledgeRepository(db_session),
        TranscriptRepository(db_session),
    )
    by_id = await service.get_by_id(test_user.id, record.id)
    assert by_id.short_summary == "Old short."
    assert by_id.audience_profile is not None
    assert by_id.audience_profile.audience_type == "business"

    by_asset = await service.get_for_asset(test_user.id, record.asset_id)
    assert by_asset.id == record.id

    listed = await service.list_for_project(test_user.id, record.project_id)
    assert listed.total == 1


async def test_knowledge_service_not_found(db_session, test_user) -> None:
    service = KnowledgeService(
        KnowledgeRepository(db_session),
        TranscriptRepository(db_session),
    )
    with pytest.raises(NotFoundError):
        await service.get_by_id(test_user.id, uuid.uuid4())


async def test_knowledge_service_regenerate_keywords(db_session, test_user) -> None:
    record, _ = await _seed(db_session, test_user)
    generator = MagicMock()
    generator.regenerate_keywords.return_value = ["innovation", "strategy"]

    service = KnowledgeService(
        KnowledgeRepository(db_session),
        TranscriptRepository(db_session),
        generator=generator,
    )
    result = await service.regenerate(test_user.id, record.id, ["keywords"])
    assert result.keywords[0].keyword == "innovation"
    generator.regenerate_keywords.assert_called_once()


async def test_knowledge_service_regenerate_invalid_component(db_session, test_user) -> None:
    record, _ = await _seed(db_session, test_user)
    service = KnowledgeService(
        KnowledgeRepository(db_session),
        TranscriptRepository(db_session),
    )
    with pytest.raises(ValidationError):
        await service.regenerate(test_user.id, record.id, ["invalid"])


async def test_knowledge_service_regenerate_no_transcript(db_session, test_user) -> None:
    record, _ = await _seed(db_session, test_user)
    transcript = await TranscriptRepository(db_session).get_by_id(record.transcript_id)
    assert transcript is not None
    transcript.content = ""
    await db_session.flush()

    service = KnowledgeService(
        KnowledgeRepository(db_session),
        TranscriptRepository(db_session),
    )
    with pytest.raises(ValidationError):
        await service.regenerate(test_user.id, record.id, ["summary"])
