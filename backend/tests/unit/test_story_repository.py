"""Unit tests for story repository."""
from __future__ import annotations

import pytest

from app.ai.storytelling.schemas import StoryGenerationResult, StoryScoreResult, StoryVersionResult
from app.models.knowledge import KnowledgeRecord, KnowledgeStatus
from app.repositories.story import StoryRepository


@pytest.mark.asyncio
async def test_story_repository_create_and_save(db_session, test_user):
    from app.models.asset import Asset, AssetType
    from app.models.project import Project
    from app.models.transcript import Transcript

    project = Project(owner_id=test_user.id, title="Story Repo")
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

    repo = StoryRepository(db_session)
    story = await repo.create_pending(
        project_id=project.id,
        knowledge_record_id=knowledge.id,
        story_type="impact_story",
        audience="donors",
        framework_type="challenge_action_impact",
    )
    result = StoryGenerationResult(
        story_type="impact_story",
        audience="donors",
        framework_type="challenge_action_impact",
        versions=[StoryVersionResult(version="short", title="Title", content="Story text")],
        score=StoryScoreResult(
            clarity=8,
            emotional_strength=8,
            narrative_flow=8,
            persuasiveness=8,
            completeness=8,
            overall_score=8,
        ),
    )
    await repo.save_generation(story, result)
    loaded = await repo.get_by_id_for_owner(story.id, test_user.id)
    assert loaded is not None
    assert loaded.status == "completed"
    assert len(loaded.versions) == 1
    assert len(loaded.scores) == 1
