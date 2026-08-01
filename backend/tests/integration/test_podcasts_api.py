"""Integration tests for podcast API."""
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
    project = await ProjectRepository(db_session).create(owner_id=test_user.id, title="Podcast API")
    asset = await AssetRepository(db_session).create(
        project_id=project.id,
        file_name="interview.mp3",
        original_filename="interview.mp3",
        file_type=AssetType.AUDIO,
        mime_type="audio/mpeg",
        storage_path=f"{project.id}/interview.mp3",
        size=1024,
    )
    transcript = Transcript(
        asset_id=asset.id,
        project_id=project.id,
        language="en",
        content="One hour interview about community health programs.",
        status=TranscriptStatus.COMPLETED.value,
        progress_percent=100,
    )
    db_session.add(transcript)
    await db_session.flush()
    knowledge = KnowledgeRecord(
        asset_id=asset.id,
        project_id=project.id,
        transcript_id=transcript.id,
        short_summary="Health interview summary",
        medium_summary="Discussion on community health outcomes.",
        detailed_summary="Detailed interview transcript summary.",
        status=KnowledgeStatus.COMPLETED.value,
        progress_percent=100,
    )
    db_session.add(knowledge)
    await db_session.flush()
    return project, knowledge


def _mock_podcast_json():
    return json.dumps(
        {
            "working_title": "Health Voices",
            "title_options": {"interview": ["Health Voices", "Community Care"]},
            "descriptions": {"short": "Short", "medium": "Medium", "long": "Long"},
            "key_takeaways": {"top_5": ["Access improved"], "top_10": ["Access improved"]},
            "outline": {"host_guide": "Guide", "discussion_points": ["Health access"]},
            "interview_questions": ["What changed?"],
            "chapters": [
                {"timestamp": "00:00", "title": "Introduction", "rank": 1},
                {"timestamp": "10:14", "title": "Discussion", "rank": 2},
            ],
            "show_notes": {"content": "Episode show notes", "metadata": {"summary": "Summary"}},
            "scripts": [
                {"script_type": "full_script", "content": "Intro and discussion script"},
                {"script_type": "multi_host", "content": "Host A: Hello\nHost B: Welcome"},
            ],
        }
    )


@patch(
    "app.ai.podcast.generators.base.OllamaProvider.generate_sync",
    side_effect=[
        _mock_podcast_json(),
        json.dumps(
            {
                "structure": 8,
                "clarity": 8,
                "engagement": 8,
                "flow": 8,
                "audience_fit": 8,
                "overall_score": 8,
                "analysis_notes": "Good",
            }
        ),
    ],
)
async def test_generate_podcast_from_knowledge(mock_llm, client: AsyncClient, db_session, auth_headers, test_user):
    project, knowledge = await _seed_knowledge(db_session, test_user)
    response = await client.post(
        "/api/v1/podcasts/generate",
        headers=auth_headers,
        json={
            "knowledge_record_id": str(knowledge.id),
            "podcast_format": "interview_podcast",
            "audience": "donors",
            "template_type": "ngo_podcast",
            "background": False,
        },
    )
    assert response.status_code == 202
    body = response.json()
    assert body["enqueued"] is False
    assert body["items"][0]["episode"]["working_title"] == "Health Voices"
    assert len(body["items"][0]["chapters"]) == 2
    assert len(body["items"][0]["scripts"]) == 2

    podcast_id = body["items"][0]["id"]
    get_resp = await client.get(f"/api/v1/podcasts/{podcast_id}", headers=auth_headers)
    assert get_resp.status_code == 200

    listed = await client.get(f"/api/v1/podcasts/project/{project.id}", headers=auth_headers)
    assert listed.status_code == 200
    assert listed.json()["total"] >= 1


@patch("app.workers.jobs.podcast.enqueue_podcast_generation")
async def test_podcast_background_enqueue(
    mock_enqueue, client: AsyncClient, db_session, auth_headers, test_user
):
    _project, knowledge = await _seed_knowledge(db_session, test_user)
    response = await client.post(
        "/api/v1/podcasts/generate",
        headers=auth_headers,
        json={
            "knowledge_record_id": str(knowledge.id),
            "background": True,
        },
    )
    assert response.status_code == 202
    assert response.json()["enqueued"] is True
    mock_enqueue.assert_called_once()
