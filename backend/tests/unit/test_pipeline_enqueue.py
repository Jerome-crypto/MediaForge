"""Unit tests for pipeline enqueue."""
from __future__ import annotations

import uuid
from contextlib import contextmanager
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.models.asset import Asset, AssetType
from app.models.project import Project
from app.models.user import User, UserRole
from app.core.security import hash_password
from app.services.pipeline_runner import enqueue_content_intelligence_pipeline


@pytest.fixture
def sync_db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = factory()

    user = User(
        name="U",
        email="enqueue@example.com",
        password_hash=hash_password("x"),
        role=UserRole.CREATOR.value,
    )
    session.add(user)
    session.flush()
    project = Project(owner_id=user.id, title="P")
    session.add(project)
    session.flush()
    asset = Asset(
        project_id=project.id,
        file_name="v.mp4",
        original_filename="v.mp4",
        file_type=AssetType.VIDEO.value,
        mime_type="video/mp4",
        storage_path="p/v.mp4",
        size=100,
    )
    session.add(asset)
    session.commit()

    @contextmanager
    def scope():
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise

    yield asset, scope
    session.close()
    engine.dispose()


def test_enqueue_video_triggers_audio_extraction(sync_db) -> None:
    asset, scope = sync_db
    with (
        patch("app.services.pipeline_runner.sync_session_scope", scope),
        patch("app.workers.jobs.pipeline.audio_extraction_job") as mock_job,
    ):
        mock_job.send = MagicMock()
        enqueue_content_intelligence_pipeline(asset.id, AssetType.VIDEO.value)
        mock_job.send.assert_called_once_with(str(asset.id))


def test_enqueue_audio_triggers_transcription(sync_db) -> None:
    asset, scope = sync_db
    asset.file_type = AssetType.AUDIO.value
    with (
        patch("app.services.pipeline_runner.sync_session_scope", scope),
        patch("app.workers.jobs.pipeline.transcription_job") as mock_job,
    ):
        mock_job.send = MagicMock()
        enqueue_content_intelligence_pipeline(asset.id, AssetType.AUDIO.value)
        mock_job.send.assert_called_once()
