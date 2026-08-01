"""Unit tests for podcast repository."""
from __future__ import annotations

import pytest

from app.ai.podcast.schemas import (
    PodcastChapterResult,
    PodcastGenerationResult,
    PodcastScoreResult,
    PodcastScriptResult,
)
from app.models.knowledge import KnowledgeRecord, KnowledgeStatus
from app.repositories.podcast import PodcastRepository


@pytest.mark.asyncio
async def test_podcast_repository_create_and_save(db_session, test_user):
    from app.models.asset import Asset, AssetType
    from app.models.project import Project
    from app.models.transcript import Transcript

    project = Project(owner_id=test_user.id, title="Podcast Repo")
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
    transcript = Transcript(asset_id=asset.id, project_id=project.id, content="Interview")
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

    repo = PodcastRepository(db_session)
    podcast = await repo.create_pending(
        project_id=project.id,
        knowledge_record_id=knowledge.id,
        podcast_format="interview_podcast",
        audience="donors",
        template_type="ngo_podcast",
    )
    result = PodcastGenerationResult(
        podcast_format="interview_podcast",
        audience="donors",
        template_type="ngo_podcast",
        working_title="Episode Title",
        show_notes_content="Show notes",
        chapters=[PodcastChapterResult(timestamp_label="00:00", title="Intro", rank=1)],
        scripts=[PodcastScriptResult(script_type="full_script", content="Script")],
        score=PodcastScoreResult(
            structure=8,
            clarity=8,
            engagement=8,
            flow=8,
            audience_fit=8,
            overall_score=8,
        ),
    )
    await repo.save_generation(podcast, result)
    loaded = await repo.get_by_id_for_owner(podcast.id, test_user.id)
    assert loaded is not None
    assert loaded.status == "completed"
    assert loaded.episode is not None
    assert len(loaded.chapters) == 1
    assert len(loaded.scripts) == 1
    assert len(loaded.scores) == 1
