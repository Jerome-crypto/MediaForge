"""Integration tests for stories API."""
from __future__ import annotations

import json
from unittest.mock import patch

from httpx import AsyncClient

from app.models.asset import AssetType
from app.models.knowledge import KnowledgeRecord, KnowledgeStatus
from app.models.transcript import Transcript, TranscriptStatus
from app.repositories.asset import AssetRepository
from app.repositories.project import ProjectRepository


async def _seed_knowledge(db_session, test_user):
    project = await ProjectRepository(db_session).create(owner_id=test_user.id, title="Story API")
    asset = await AssetRepository(db_session).create(
        project_id=project.id,
        file_name="meeting.mp3",
        original_filename="meeting.mp3",
        file_type=AssetType.AUDIO,
        mime_type="audio/mpeg",
        storage_path=f"{project.id}/meeting.mp3",
        size=1024,
    )
    transcript = Transcript(
        asset_id=asset.id,
        project_id=project.id,
        language="en",
        content="Interview and report discussion with beneficiaries and outcomes.",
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
        medium_summary="Medium summary",
        detailed_summary="Detailed summary",
        status=KnowledgeStatus.COMPLETED.value,
        progress_percent=100,
    )
    db_session.add(knowledge)
    await db_session.flush()
    return project, knowledge


def _mock_story_json():
    return json.dumps(
        {
            "framework_type": "challenge_action_impact",
            "versions": [
                {"version": "short", "title": "Story", "content": "Short story"},
                {"version": "medium", "title": "Story", "content": "Medium story"},
                {"version": "long", "title": "Story", "content": "Long story"},
            ],
            "quotes": [{"quote_type": "impact_quote", "quote_text": "Hope returned", "rank": 1}],
            "story_arc": {
                "beginning": "Start",
                "challenge": "Challenge",
                "action": "Action",
                "result": "Result",
            },
        }
    )


@patch(
    "app.ai.storytelling.generators.base.OllamaProvider.generate_sync",
    side_effect=[
        json.dumps({"framework_type": "challenge_action_impact"}),
        _mock_story_json(),
        json.dumps(
            {
                "clarity": 8,
                "emotional_strength": 7,
                "narrative_flow": 8,
                "persuasiveness": 8,
                "completeness": 8,
                "overall_score": 7.8,
                "analysis_notes": "Good",
            }
        ),
    ],
)
async def test_generate_story(mock_llm, client: AsyncClient, db_session, auth_headers, test_user):
    _project, knowledge = await _seed_knowledge(db_session, test_user)
    response = await client.post(
        "/api/v1/stories/generate",
        headers=auth_headers,
        json={
            "knowledge_record_id": str(knowledge.id),
            "story_types": ["impact_story"],
            "audience": "donors",
            "background": False,
        },
    )
    assert response.status_code == 202
    body = response.json()
    assert body["enqueued"] is False
    assert body["items"][0]["story_type"] == "impact_story"
    assert len(body["items"][0]["versions"]) >= 1


@patch("app.workers.jobs.story.enqueue_story_batch")
async def test_batch_story_generation_enqueues(
    mock_enqueue, client: AsyncClient, db_session, auth_headers, test_user
):
    project, knowledge = await _seed_knowledge(db_session, test_user)
    response = await client.post(
        "/api/v1/stories/generate",
        headers=auth_headers,
        json={
            "knowledge_record_id": str(knowledge.id),
            "story_types": ["impact_story", "case_study", "success_story"],
            "audience": "donors",
            "background": True,
        },
    )
    assert response.status_code == 202
    assert response.json()["enqueued"] is True
    mock_enqueue.assert_called_once()

    story_id = response.json()["items"][0]["id"]
    item = await client.get(f"/api/v1/stories/{story_id}", headers=auth_headers)
    assert item.status_code == 200

    listed = await client.get(f"/api/v1/stories/project/{project.id}", headers=auth_headers)
    assert listed.status_code == 200
    assert listed.json()["total"] >= 1
