"""Unit tests for generated content repository."""
from __future__ import annotations

import uuid

import pytest

from app.ai.content_studio.schemas import GenerationResult, VersionResult
from app.models.generated_content import GeneratedContent, GenerationStatus
from app.models.knowledge import KnowledgeRecord, KnowledgeStatus
from app.repositories.generated_content import GeneratedContentRepository


@pytest.mark.asyncio
async def test_create_and_save_generation(db_session, test_user):
    from app.models.asset import Asset, AssetType
    from app.models.project import Project
    from app.models.transcript import Transcript

    project = Project(owner_id=test_user.id, title="Content Repo")
    db_session.add(project)
    await db_session.flush()

    asset = Asset(
        project_id=project.id,
        file_name="a.mp3",
        original_filename="a.mp3",
        file_type=AssetType.AUDIO.value,
        mime_type="audio/mpeg",
        storage_path="p/a.mp3",
        size=100,
    )
    db_session.add(asset)
    await db_session.flush()

    transcript = Transcript(asset_id=asset.id, project_id=project.id, content="Hello")
    db_session.add(transcript)
    await db_session.flush()

    knowledge = KnowledgeRecord(
        asset_id=asset.id,
        project_id=project.id,
        transcript_id=transcript.id,
        status=KnowledgeStatus.COMPLETED.value,
        progress_percent=100,
    )
    db_session.add(knowledge)
    await db_session.flush()

    repo = GeneratedContentRepository(db_session)
    record = await repo.create_pending(
        project_id=project.id,
        knowledge_record_id=knowledge.id,
        content_type="facebook_post",
        tone="professional",
    )
    assert record.status == GenerationStatus.PENDING.value

    result = GenerationResult(
        content_type="facebook_post",
        tone="professional",
        versions=[VersionResult(version="short", title=None, content="Post text")],
    )
    saved = await repo.save_generation(record, result)
    assert saved.status == GenerationStatus.COMPLETED.value

    fetched = await repo.get_by_id_for_owner(saved.id, test_user.id)
    assert fetched is not None
    assert len(fetched.versions) == 1
    assert fetched.versions[0].content == "Post text"

    missing = await repo.get_by_id_for_owner(saved.id, uuid.uuid4())
    assert missing is None
