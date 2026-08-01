"""Unit tests for knowledge repository."""
from __future__ import annotations

import uuid

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.ai.knowledge.schemas import (
    KnowledgeEntity,
    KnowledgeProfile,
    KnowledgeQuote,
    KnowledgeTopic,
)
from app.db.base import Base
from app.models.asset import Asset, AssetType
from app.models.knowledge import KnowledgeRecord, KnowledgeStatus
from app.models.project import Project
from app.models.transcript import Transcript
from app.models.user import User, UserRole
from app.core.security import hash_password
from app.repositories.knowledge import KnowledgeRepository


def _seed_sync(session):
    user = User(
        name="U",
        email="repo@example.com",
        password_hash=hash_password("x"),
        role=UserRole.CREATOR.value,
    )
    session.add(user)
    session.flush()
    project = Project(owner_id=user.id, title="Repo")
    session.add(project)
    session.flush()
    asset = Asset(
        project_id=project.id,
        file_name="a.mp3",
        original_filename="a.mp3",
        file_type=AssetType.AUDIO.value,
        mime_type="audio/mpeg",
        storage_path="p/a.mp3",
        size=100,
    )
    session.add(asset)
    session.flush()
    transcript = Transcript(
        asset_id=asset.id,
        project_id=project.id,
        content="Transcript text.",
        status="completed",
        progress_percent=100,
    )
    session.add(transcript)
    session.commit()
    return transcript


def test_knowledge_repository_sync_crud():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = factory()
    transcript = _seed_sync(session)
    repo = KnowledgeRepository(session)

    record = repo.create_pending_sync(
        asset_id=transcript.asset_id,
        project_id=transcript.project_id,
        transcript_id=transcript.id,
    )
    assert record.status == KnowledgeStatus.PENDING.value

    found = repo.get_by_transcript_sync(transcript.id)
    assert found is not None
    assert found.id == record.id

    profile = KnowledgeProfile(
        short_summary="Short.",
        medium_summary="Medium.",
        detailed_summary="Detailed.",
        keywords=["alpha", "beta"],
        topics=[KnowledgeTopic(name="Topic", is_primary=True)],
        entities=[KnowledgeEntity(entity_type="person", name="Jane")],
        sentiment="positive",
        content_type="podcast",
        audience_type="creator",
        content_intent="motivate",
        key_takeaways=["Takeaway"],
        frequently_mentioned_ideas=["idea"],
        action_items=["Act"],
        recommendations=["Rec"],
        important_quotes=[KnowledgeQuote(text="Quote", speaker="Host")],
    )
    repo.save_profile_sync(record, profile)
    loaded = repo.get_by_id_sync(record.id)
    assert loaded is not None
    assert loaded.short_summary == "Short."
    assert loaded.audience_profile is not None
    assert loaded.audience_profile.audience_type == "creator"
    assert len(loaded.keywords) == 2
    assert len(loaded.quotes) == 1

    repo.mark_failed_sync(loaded, "boom")
    assert loaded.status == KnowledgeStatus.FAILED.value
    assert loaded.error_message == "boom"

    session.close()
    engine.dispose()


async def test_knowledge_repository_async_queries(db_session, test_user):
    from app.models.knowledge import (
        AudienceProfile,
        ContentIntentRecord,
        KnowledgeKeyword,
    )
    from app.repositories.asset import AssetRepository
    from app.repositories.project import ProjectRepository

    project = await ProjectRepository(db_session).create(
        owner_id=test_user.id, title="Async Repo"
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
        content="Text",
        status="completed",
        progress_percent=100,
    )
    db_session.add(transcript)
    await db_session.flush()

    record = KnowledgeRecord(
        asset_id=asset.id,
        project_id=project.id,
        transcript_id=transcript.id,
        short_summary="S",
        status=KnowledgeStatus.COMPLETED.value,
        progress_percent=100,
    )
    db_session.add(record)
    await db_session.flush()
    db_session.add(AudienceProfile(knowledge_record_id=record.id, audience_type="school"))
    db_session.add(ContentIntentRecord(knowledge_record_id=record.id, primary_intent="train"))
    db_session.add(KnowledgeKeyword(knowledge_record_id=record.id, keyword="lesson", rank=1))
    await db_session.commit()

    repo = KnowledgeRepository(db_session)
    by_id = await repo.get_by_id_for_owner(record.id, test_user.id)
    assert by_id is not None
    assert by_id.audience_profile.audience_type == "school"

    by_asset = await repo.get_by_asset_for_owner(asset.id, test_user.id)
    assert by_asset is not None

    listed = await repo.list_for_project(project.id, test_user.id)
    assert len(listed) == 1

    missing = await repo.get_by_id_for_owner(record.id, uuid.uuid4())
    assert missing is None
