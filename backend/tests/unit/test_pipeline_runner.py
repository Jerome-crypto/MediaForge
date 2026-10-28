"""Unit tests for pipeline runner."""
from __future__ import annotations

from contextlib import contextmanager
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.ai.knowledge.schemas import KnowledgeEntity, KnowledgeProfile, KnowledgeTopic
from app.ai.whisper.service import TranscriptionResult, WhisperSegment
from app.db.base import Base
from app.models.asset import Asset, AssetType
from app.models.project import Project
from app.models.transcript import Transcript
from app.models.user import User, UserRole
from app.core.security import hash_password
from app.services.pipeline_runner import PipelineRunner


def test_audio_pipeline_end_to_end():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = factory()

    user = User(
        name="Owner",
        email="pipeline@example.com",
        password_hash=hash_password("password123"),
        role=UserRole.CREATOR.value,
    )
    session.add(user)
    session.flush()
    project = Project(owner_id=user.id, title="Pipeline Project")
    session.add(project)
    session.flush()
    asset = Asset(
        project_id=project.id,
        file_name="recording.mp3",
        original_filename="recording.mp3",
        file_type=AssetType.AUDIO.value,
        mime_type="audio/mpeg",
        storage_path=f"{project.id}/asset/recording.mp3",
        size=1024,
    )
    session.add(asset)
    session.flush()
    transcript = Transcript(asset_id=asset.id, project_id=project.id)
    session.add(transcript)
    session.commit()

    @contextmanager
    def scope():
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise

    transcription = TranscriptionResult(
        text="This is a podcast about entrepreneurship and business growth.",
        language="en",
        duration=120.0,
        confidence_score=0.92,
        segments=[
            WhisperSegment(start=0.0, end=5.0, text="This is a podcast", confidence=0.9)
        ],
    )
    profile = KnowledgeProfile(
        short_summary="Short.",
        medium_summary="A podcast on entrepreneurship.",
        detailed_summary="Detailed " * 20,
        keywords=["entrepreneurship", "business", "startup"],
        topics=[KnowledgeTopic(name="Business Development", is_primary=True)],
        entities=[KnowledgeEntity(entity_type="person", name="Host")],
        sentiment="positive",
        content_type="podcast",
        language="en",
        audience_type="business",
        content_intent="educate",
    )

    with (
        patch("app.services.pipeline_runner.sync_session_scope", scope),
        patch("app.services.pipeline_runner.get_object", return_value=b"audio-bytes"),
        patch("app.services.pipeline_runner.put_object"),
        patch("app.services.pipeline_runner.download_file"),
        patch("app.services.pipeline_runner.WhisperService.transcribe", return_value=transcription),
        patch("app.workers.jobs.knowledge.knowledge_generation_job.send"),
        patch(
            "app.services.knowledge_runner.KnowledgeGenerationService.generate_full",
            return_value=profile,
        ),
        patch("app.services.knowledge_runner.put_object"),
        patch("app.services.knowledge_runner.sync_session_scope", scope),
    ):
        runner = PipelineRunner()
        runner.run_transcription(str(transcript.id))
        runner.run_intelligence_generation(str(transcript.id))

    session.refresh(transcript)
    assert transcript.status == "completed"
    assert transcript.content

    from app.models.knowledge import KnowledgeRecord

    record = (
        session.query(KnowledgeRecord)
        .filter(KnowledgeRecord.transcript_id == transcript.id)
        .one()
    )
    assert record.status == "completed"
    assert record.medium_summary
    assert len(record.keywords) == 3
    assert record.content_type == "podcast"

    session.close()
    engine.dispose()
