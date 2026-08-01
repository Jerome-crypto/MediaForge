"""Unit tests for knowledge runner."""
from __future__ import annotations

import uuid
from contextlib import contextmanager
from unittest.mock import patch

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
from app.models.project import Project
from app.models.transcript import Transcript
from app.models.user import User, UserRole
from app.core.security import hash_password
from app.services.knowledge_runner import KnowledgeRunner


def test_knowledge_runner_full_generation():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = factory()

    user = User(
        name="U", email="kr@example.com",
        password_hash=hash_password("x"), role=UserRole.CREATOR.value,
    )
    session.add(user)
    session.flush()
    project = Project(owner_id=user.id, title="KR")
    session.add(project)
    session.flush()
    asset = Asset(
        project_id=project.id, file_name="a.mp3", original_filename="a.mp3",
        file_type=AssetType.AUDIO.value, mime_type="audio/mpeg",
        storage_path="p/a.mp3", size=100,
    )
    session.add(asset)
    session.flush()
    transcript = Transcript(
        asset_id=asset.id, project_id=project.id,
        content="Podcast about entrepreneurship and business.",
        status="completed", progress_percent=70,
    )
    session.add(transcript)
    session.commit()

    profile = KnowledgeProfile(
        short_summary="Short.",
        medium_summary="Medium summary.",
        detailed_summary="Detailed " * 20,
        keywords=["entrepreneurship", "business"],
        topics=[KnowledgeTopic(name="Business", is_primary=True)],
        entities=[KnowledgeEntity(entity_type="person", name="Host")],
        sentiment="positive",
        content_type="podcast",
        audience_type="business",
        content_intent="educate",
        key_takeaways=["Growth matters"],
        important_quotes=[KnowledgeQuote(text="Great quote", speaker="Host")],
    )

    @contextmanager
    def scope():
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise

    with (
        patch("app.services.knowledge_runner.sync_session_scope", scope),
        patch("app.services.knowledge_runner.put_object"),
        patch(
            "app.services.knowledge_runner.KnowledgeGenerationService.generate_full",
            return_value=profile,
        ),
    ):
        KnowledgeRunner().run_full_generation(str(transcript.id))

    from app.models.knowledge import KnowledgeRecord

    record = session.query(KnowledgeRecord).filter_by(transcript_id=transcript.id).one()
    assert record.status == "completed"
    assert record.short_summary == "Short."
    assert len(record.keywords) == 2
    assert record.audience_profile.audience_type == "business"

    session.close()
    engine.dispose()


def test_knowledge_runner_regeneration():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = factory()

    user = User(
        name="U", email="kr2@example.com",
        password_hash=hash_password("x"), role=UserRole.CREATOR.value,
    )
    session.add(user)
    session.flush()
    project = Project(owner_id=user.id, title="KR2")
    session.add(project)
    session.flush()
    asset = Asset(
        project_id=project.id, file_name="b.mp3", original_filename="b.mp3",
        file_type=AssetType.AUDIO.value, mime_type="audio/mpeg",
        storage_path="p/b.mp3", size=100,
    )
    session.add(asset)
    session.flush()
    transcript = Transcript(
        asset_id=asset.id, project_id=project.id,
        content="Content about NGOs and fundraising.",
        status="completed", progress_percent=100,
    )
    session.add(transcript)
    session.flush()

    from app.models.knowledge import (
        AudienceProfile,
        ContentIntentRecord,
        KnowledgeRecord,
        KnowledgeStatus,
    )

    record = KnowledgeRecord(
        asset_id=asset.id,
        project_id=project.id,
        transcript_id=transcript.id,
        short_summary="Old.",
        medium_summary="Old medium.",
        detailed_summary="Old detailed.",
        sentiment="neutral",
        content_type="other",
        status=KnowledgeStatus.COMPLETED.value,
        progress_percent=100,
    )
    session.add(record)
    session.flush()
    session.add(AudienceProfile(knowledge_record_id=record.id, audience_type="general"))
    session.add(ContentIntentRecord(knowledge_record_id=record.id, primary_intent="inform"))
    session.commit()

    @contextmanager
    def scope():
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise

    with (
        patch("app.services.knowledge_runner.sync_session_scope", scope),
        patch(
            "app.services.knowledge_runner.KnowledgeGenerationService.regenerate_keywords",
            return_value=["ngo", "fundraising"],
        ),
    ):
        KnowledgeRunner().run_regeneration(str(record.id), ["keywords"])

    refreshed = session.query(KnowledgeRecord).filter_by(id=record.id).one()
    assert refreshed.status == "completed"
    assert len(refreshed.keywords) == 2
    assert refreshed.keywords[0].keyword == "ngo"

    session.close()
    engine.dispose()


def test_knowledge_runner_missing_transcript():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = factory()

    from app.models.knowledge import KnowledgeRecord, KnowledgeStatus

    record = KnowledgeRecord(
        asset_id=uuid.uuid4(),
        project_id=uuid.uuid4(),
        transcript_id=uuid.uuid4(),
        status=KnowledgeStatus.COMPLETED.value,
        progress_percent=100,
    )
    session.add(record)
    session.commit()

    @contextmanager
    def scope():
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise

    with patch("app.services.knowledge_runner.sync_session_scope", scope):
        KnowledgeRunner().run_full_generation(str(uuid.uuid4()))

    session.close()
    engine.dispose()
