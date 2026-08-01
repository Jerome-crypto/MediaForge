"""Integration tests for story video API."""
from __future__ import annotations

import uuid
from unittest.mock import patch

from httpx import AsyncClient

from app.ai.storytelling.schemas import StoryGenerationResult, StoryScoreResult, StoryVersionResult
from app.ai.video_studio.schemas import (
    RenderPlan,
    ScenePlan,
    SubtitlePlan,
    VideoGenerationResult,
    VideoScoreResult,
)
from app.models.asset import AssetType
from app.models.knowledge import KnowledgeRecord, KnowledgeStatus
from app.models.transcript import Transcript, TranscriptStatus
from app.repositories.asset import AssetRepository
from app.repositories.project import ProjectRepository
from app.repositories.story import StoryRepository


async def _seed_story(db_session, test_user):
    project = await ProjectRepository(db_session).create(owner_id=test_user.id, title="Video API")
    asset = await AssetRepository(db_session).create(
        project_id=project.id,
        file_name="community_training.jpg",
        original_filename="community_training.jpg",
        file_type=AssetType.IMAGE,
        mime_type="image/jpeg",
        storage_path=f"{project.id}/community_training.jpg",
        size=2048,
    )
    transcript = Transcript(
        asset_id=asset.id,
        project_id=project.id,
        language="en",
        content="Community training program with measurable impact.",
        status=TranscriptStatus.COMPLETED.value,
        progress_percent=100,
    )
    db_session.add(transcript)
    await db_session.flush()
    knowledge = KnowledgeRecord(
        asset_id=asset.id,
        project_id=project.id,
        transcript_id=transcript.id,
        short_summary="Summary",
        status=KnowledgeStatus.COMPLETED.value,
        progress_percent=100,
    )
    db_session.add(knowledge)
    await db_session.flush()
    story_repo = StoryRepository(db_session)
    story = await story_repo.create_pending(
        project_id=project.id,
        knowledge_record_id=knowledge.id,
        story_type="impact_story",
        audience="donors",
        framework_type="challenge_action_impact",
    )
    await story_repo.save_generation(
        story,
        StoryGenerationResult(
            story_type="impact_story",
            audience="donors",
            framework_type="challenge_action_impact",
            versions=[
                StoryVersionResult(version="long", title="Impact Story", content="Long story content.")
            ],
            score=StoryScoreResult(
                clarity=8,
                emotional_strength=8,
                narrative_flow=8,
                persuasiveness=8,
                completeness=8,
                overall_score=8,
            ),
        ),
    )
    story.arc_beginning = "Community training began."
    story.arc_challenge = "Limited resources."
    story.arc_action = "Partners mobilized."
    story.arc_result = "Outcomes improved."
    await db_session.flush()
    return project, story, asset


def _mock_video_result(project_id, video_project_id):
    return VideoGenerationResult(
        video_plan={"scene_count": 4, "narration_synced": False},
        scenes=[
            ScenePlan(
                rank=1,
                title="Intro",
                description="Intro",
                narrative_section="intro",
                scene_type="intro",
                duration_seconds=5,
                start_offset_seconds=0,
            )
        ],
        subtitles=[
            SubtitlePlan(format="srt", language="en", content="1\n00:00:00,000 --> 00:00:05,000\nIntro\n", storage_path=f"{project_id}/{video_project_id}/captions.srt")
        ],
        renders=[
            RenderPlan(
                render_type="final",
                aspect_ratio="16_9",
                resolution="1080p",
                format="mp4",
                storage_path=f"{project_id}/{video_project_id}/16_9_1080p_final.mp4",
                duration_seconds=30,
                file_size=1000,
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


@patch("app.services.video.signed_url", return_value="https://minio.test/video")
@patch("app.ai.video_studio.engine.StoryVideoEngine.generate_video")
async def test_story_to_video(mock_generate, _mock_url, client: AsyncClient, db_session, auth_headers, test_user):
    project, story, _asset = await _seed_story(db_session, test_user)
    video_project_id = uuid.uuid4()
    mock_generate.return_value = _mock_video_result(project.id, video_project_id)

    response = await client.post(
        "/api/v1/videos/generate",
        headers=auth_headers,
        json={
            "project_id": str(project.id),
            "story_id": str(story.id),
            "template_type": "ngo_impact_story",
            "aspect_ratios": ["16_9", "9_16", "1_1"],
            "resolution": "1080p",
            "background": False,
        },
    )
    assert response.status_code == 202
    body = response.json()
    assert body["enqueued"] is False
    assert body["item"]["status"] == "completed"
    assert len(body["item"]["scenes"]) >= 1
    assert len(body["item"]["renders"]) >= 1

    video_id = body["item"]["id"]
    get_resp = await client.get(f"/api/v1/videos/{video_id}", headers=auth_headers)
    assert get_resp.status_code == 200


@patch("app.workers.jobs.video.enqueue_story_video_generation")
async def test_video_background_enqueue(
    mock_enqueue, client: AsyncClient, db_session, auth_headers, test_user
):
    project, story, _asset = await _seed_story(db_session, test_user)
    response = await client.post(
        "/api/v1/videos/generate",
        headers=auth_headers,
        json={
            "project_id": str(project.id),
            "story_id": str(story.id),
            "background": True,
        },
    )
    assert response.status_code == 202
    assert response.json()["enqueued"] is True
    mock_enqueue.assert_called_once()


@patch("app.services.video.signed_url", return_value="https://minio.test/video")
@patch("app.ai.video_studio.engine.StoryVideoEngine.generate_video")
async def test_list_regenerate_and_delete_video(
    mock_generate, _mock_url, client: AsyncClient, db_session, auth_headers, test_user
):
    project, story, _asset = await _seed_story(db_session, test_user)
    mock_generate.return_value = _mock_video_result(project.id, uuid.uuid4())

    create = await client.post(
        "/api/v1/videos/generate",
        headers=auth_headers,
        json={
            "project_id": str(project.id),
            "story_id": str(story.id),
            "background": False,
        },
    )
    video_id = create.json()["item"]["id"]

    listed = await client.get(f"/api/v1/videos/project/{project.id}", headers=auth_headers)
    assert listed.status_code == 200
    assert listed.json()["total"] == 1

    mock_generate.return_value = _mock_video_result(project.id, uuid.UUID(video_id))
    regen = await client.post(
        "/api/v1/videos/regenerate",
        headers=auth_headers,
        json={"video_project_id": video_id, "resolution": "720p"},
    )
    assert regen.status_code == 200
    assert regen.json()["resolution"] == "720p"

    deleted = await client.delete(f"/api/v1/videos/{video_id}", headers=auth_headers)
    assert deleted.status_code == 204

    missing = await client.get(f"/api/v1/videos/{video_id}", headers=auth_headers)
    assert missing.status_code == 404
