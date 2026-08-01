"""Integration tests for content API."""
from __future__ import annotations

import json
import uuid
from unittest.mock import patch

from httpx import AsyncClient

from app.models.asset import AssetType
from app.models.knowledge import KnowledgeRecord, KnowledgeStatus
from app.models.transcript import Transcript, TranscriptStatus
from app.repositories.asset import AssetRepository
from app.repositories.project import ProjectRepository


async def _seed_knowledge(db_session, test_user):
    project = await ProjectRepository(db_session).create(
        owner_id=test_user.id, title="Content Project"
    )
    asset = await AssetRepository(db_session).create(
        project_id=project.id,
        file_name="meeting.mp3",
        original_filename="meeting.mp3",
        file_type=AssetType.AUDIO,
        mime_type="audio/mpeg",
        storage_path=f"{project.id}/meeting.mp3",
        size=2048,
    )
    transcript = Transcript(
        asset_id=asset.id,
        project_id=project.id,
        language="en",
        content="Meeting about community water access and donor engagement.",
        status=TranscriptStatus.COMPLETED.value,
        progress_percent=100,
    )
    db_session.add(transcript)
    await db_session.flush()

    record = KnowledgeRecord(
        asset_id=asset.id,
        project_id=project.id,
        transcript_id=transcript.id,
        short_summary="Water program meeting summary.",
        medium_summary="Discussion on water access outcomes and donor updates.",
        detailed_summary="Detailed notes from the community water meeting.",
        status=KnowledgeStatus.COMPLETED.value,
        progress_percent=100,
    )
    db_session.add(record)
    await db_session.flush()
    return project, record


def _mock_llm_response():
    return json.dumps(
        {
            "versions": [
                {"version": "short", "content": "Short generated post."},
                {"version": "medium", "content": "Medium generated post with more detail."},
                {"version": "long", "content": "Long generated post with full narrative."},
            ]
        }
    )


@patch(
    "app.ai.content_studio.generators.base.OllamaProvider.generate_sync",
    return_value=_mock_llm_response(),
)
async def test_generate_facebook_from_knowledge(mock_llm, client: AsyncClient, db_session, auth_headers, test_user):
    project, record = await _seed_knowledge(db_session, test_user)
    response = await client.post(
        "/api/v1/content/generate",
        headers=auth_headers,
        json={
            "knowledge_record_id": str(record.id),
            "content_types": ["facebook_post"],
            "tone": "professional",
            "background": False,
        },
    )
    assert response.status_code == 202
    body = response.json()
    assert body["enqueued"] is False
    assert len(body["items"]) == 1
    assert body["items"][0]["content_type"] == "facebook_post"
    assert body["items"][0]["status"] == "completed"
    assert len(body["items"][0]["versions"]) == 3


@patch(
    "app.ai.content_studio.generators.base.OllamaProvider.generate_sync",
    return_value=_mock_llm_response(),
)
async def test_generate_blog_from_knowledge(mock_llm, client: AsyncClient, db_session, auth_headers, test_user):
    project, record = await _seed_knowledge(db_session, test_user)
    response = await client.post(
        "/api/v1/content/generate",
        headers=auth_headers,
        json={
            "knowledge_record_id": str(record.id),
            "content_types": ["blog_article"],
            "tone": "educational",
            "background": False,
        },
    )
    assert response.status_code == 202
    assert response.json()["items"][0]["content_type"] == "blog_article"


@patch(
    "app.ai.content_studio.generators.base.OllamaProvider.generate_sync",
    return_value=_mock_llm_response(),
)
async def test_generate_impact_story(mock_llm, client: AsyncClient, db_session, auth_headers, test_user):
    project, record = await _seed_knowledge(db_session, test_user)
    response = await client.post(
        "/api/v1/content/generate",
        headers=auth_headers,
        json={
            "knowledge_record_id": str(record.id),
            "content_types": ["impact_story"],
            "tone": "inspirational",
            "background": False,
        },
    )
    assert response.status_code == 202
    content_id = response.json()["items"][0]["id"]

    get_resp = await client.get(f"/api/v1/content/{content_id}", headers=auth_headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["versions"][0]["content"]


@patch("app.workers.jobs.content.enqueue_batch_generation")
async def test_batch_generation_enqueues(
    mock_enqueue, client: AsyncClient, db_session, auth_headers, test_user
):
    project, record = await _seed_knowledge(db_session, test_user)
    response = await client.post(
        "/api/v1/content/generate",
        headers=auth_headers,
        json={
            "knowledge_record_id": str(record.id),
            "content_types": ["facebook_post", "linkedin_post", "blog_article"],
            "tone": "professional",
            "background": True,
        },
    )
    assert response.status_code == 202
    body = response.json()
    assert body["enqueued"] is True
    assert len(body["items"]) == 3
    mock_enqueue.assert_called_once()


@patch(
    "app.ai.content_studio.generators.base.OllamaProvider.generate_sync",
    return_value=_mock_llm_response(),
)
async def test_list_get_delete_content(mock_llm, client: AsyncClient, db_session, auth_headers, test_user):
    project, record = await _seed_knowledge(db_session, test_user)
    gen = await client.post(
        "/api/v1/content/generate",
        headers=auth_headers,
        json={
            "knowledge_record_id": str(record.id),
            "content_types": ["donor_update"],
            "tone": "professional",
            "background": False,
        },
    )
    content_id = gen.json()["items"][0]["id"]

    listed = await client.get(f"/api/v1/content/project/{project.id}", headers=auth_headers)
    assert listed.status_code == 200
    assert listed.json()["total"] >= 1

    deleted = await client.delete(f"/api/v1/content/{content_id}", headers=auth_headers)
    assert deleted.status_code == 204

    missing = await client.get(f"/api/v1/content/{content_id}", headers=auth_headers)
    assert missing.status_code == 404


@patch(
    "app.ai.content_studio.generators.base.OllamaProvider.generate_sync",
    return_value=_mock_llm_response(),
)
async def test_export_content_txt(mock_llm, client: AsyncClient, db_session, auth_headers, test_user):
    project, record = await _seed_knowledge(db_session, test_user)
    gen = await client.post(
        "/api/v1/content/generate",
        headers=auth_headers,
        json={
            "knowledge_record_id": str(record.id),
            "content_types": ["facebook_post"],
            "tone": "community",
            "background": False,
        },
    )
    content_id = gen.json()["items"][0]["id"]
    export = await client.get(
        f"/api/v1/content/{content_id}/export?format=txt",
        headers=auth_headers,
    )
    assert export.status_code == 200
    assert b"facebook_post" in export.content
