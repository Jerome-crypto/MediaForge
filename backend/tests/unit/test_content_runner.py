"""Unit tests for content runner."""
from __future__ import annotations

import json
import uuid
from contextlib import contextmanager
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.models.asset import Asset, AssetType
from app.models.generated_content import GeneratedContent, GenerationStatus
from app.models.knowledge import KnowledgeRecord, KnowledgeStatus
from app.models.project import Project
from app.models.transcript import Transcript
from app.models.user import User, UserRole
from app.core.security import hash_password
from app.services.content_runner import ContentRunner


def test_content_runner_generates_and_persists():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = factory()

    user = User(
        name="U",
        email="cr@example.com",
        password_hash=hash_password("x"),
        role=UserRole.CREATOR.value,
    )
    session.add(user)
    session.flush()
    project = Project(owner_id=user.id, title="CR")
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
        content="Meeting about water access programs.",
        status="completed",
        progress_percent=100,
    )
    session.add(transcript)
    session.flush()
    knowledge = KnowledgeRecord(
        asset_id=asset.id,
        project_id=project.id,
        transcript_id=transcript.id,
        short_summary="Water program update.",
        medium_summary="Community water access improved.",
        status=KnowledgeStatus.COMPLETED.value,
        progress_percent=100,
    )
    session.add(knowledge)
    session.flush()
    content = GeneratedContent(
        project_id=project.id,
        knowledge_record_id=knowledge.id,
        content_type="facebook_post",
        tone="professional",
        status=GenerationStatus.PENDING.value,
        progress_percent=0,
    )
    session.add(content)
    session.commit()

    llm_response = json.dumps(
        {
            "versions": [
                {"version": "short", "content": "Water access improved!"},
                {"version": "medium", "content": "Our water program reached 500 families."},
                {"version": "long", "content": "Detailed update on water program outcomes."},
            ]
        }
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
        patch("app.services.content_runner.sync_session_scope", scope),
        patch(
            "app.ai.providers.openai_compatible.OpenAICompatibleProvider.generate_sync",
            return_value=llm_response,
        ),
    ):
        ContentRunner().run_single_generation(str(content.id))

    session.refresh(content)
    assert content.status == GenerationStatus.COMPLETED.value
    assert len(content.versions) == 3
