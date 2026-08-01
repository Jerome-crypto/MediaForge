"""Unit tests for video repository."""
from __future__ import annotations

import pytest

from app.ai.video_studio.schemas import (
    MatchedAssetPlan,
    RenderPlan,
    ScenePlan,
    SubtitlePlan,
    VideoGenerationResult,
    VideoScoreResult,
)
from app.models.knowledge import KnowledgeRecord, KnowledgeStatus
from app.repositories.video import VideoProjectRepository


@pytest.mark.asyncio
async def test_video_repository_create_and_save(db_session, test_user):
    from app.models.asset import Asset, AssetType
    from app.models.project import Project
    from app.models.story import Story, StoryStatus
    from app.models.transcript import Transcript

    project = Project(owner_id=test_user.id, title="Video Repo")
    db_session.add(project)
    await db_session.flush()
    asset = Asset(
        project_id=project.id,
        file_name="photo.jpg",
        original_filename="photo.jpg",
        file_type=AssetType.IMAGE.value,
        mime_type="image/jpeg",
        storage_path="p/photo.jpg",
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
    story = Story(
        project_id=project.id,
        knowledge_record_id=knowledge.id,
        story_type="impact_story",
        audience="donors",
        framework_type="challenge_action_impact",
        status=StoryStatus.COMPLETED.value,
        progress_percent=100,
    )
    db_session.add(story)
    await db_session.flush()

    repo = VideoProjectRepository(db_session)
    record = await repo.create_pending(
        project_id=project.id,
        story_id=story.id,
        narration_id=None,
        template_type="ngo_impact_story",
        aspect_ratios=["16_9"],
        resolution="1080p",
    )
    result = VideoGenerationResult(
        video_plan={"scene_count": 2},
        scenes=[
            ScenePlan(
                rank=1,
                title="Intro",
                description="Intro",
                narrative_section="intro",
                scene_type="intro",
                duration_seconds=5,
                start_offset_seconds=0,
                matched_assets=[
                    MatchedAssetPlan(asset_id=asset.id, match_score=0.8, match_reason="match")
                ],
                primary_asset_id=asset.id,
            )
        ],
        subtitles=[
            SubtitlePlan(format="srt", language="en", content="1\n00:00:00,000 --> 00:00:05,000\nIntro\n", storage_path="p/v/s.srt")
        ],
        renders=[
            RenderPlan(
                render_type="final",
                aspect_ratio="16_9",
                resolution="1080p",
                format="mp4",
                storage_path=f"{project.id}/{record.id}/16_9_1080p_final.mp4",
                duration_seconds=5,
                file_size=100,
                content_type="video/mp4",
                width=1920,
                height=1080,
            )
        ],
        score=VideoScoreResult(
            scene_coverage=8,
            narration_alignment=8,
            text_visibility=8,
            asset_utilization=8,
            story_flow=8,
            overall_score=8,
        ),
    )
    await repo.save_generation(record, result)
    loaded = await repo.get_by_id_for_owner(record.id, test_user.id)
    assert loaded is not None
    assert loaded.status == "completed"
    assert len(loaded.scenes) == 1
    assert len(loaded.renders) == 1
    assert len(loaded.subtitles) == 1
    assert len(loaded.scores) == 1
