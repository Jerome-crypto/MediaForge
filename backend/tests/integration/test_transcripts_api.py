"""Integration tests for transcript API."""
from __future__ import annotations

import uuid
from unittest.mock import patch

from httpx import AsyncClient

from app.models.asset import AssetType
from app.models.transcript import Transcript, TranscriptStatus
from app.repositories.asset import AssetRepository
from app.repositories.project import ProjectRepository


async def _seed_transcript(db_session, test_user, project_id: uuid.UUID | None = None):
    if project_id is None:
        project = await ProjectRepository(db_session).create(
            owner_id=test_user.id, title="Transcript Project"
        )
        project_id = project.id
    asset = await AssetRepository(db_session).create(
        project_id=project_id,
        file_name="audio.mp3",
        original_filename="audio.mp3",
        file_type=AssetType.AUDIO,
        mime_type="audio/mpeg",
        storage_path=f"{project_id}/audio.mp3",
        size=512,
    )
    transcript = Transcript(
        asset_id=asset.id,
        project_id=project_id,
        language="en",
        content="Hello world transcript",
        word_count=3,
        duration=5.0,
        confidence_score=0.95,
        status=TranscriptStatus.COMPLETED.value,
        progress_percent=100,
    )
    db_session.add(transcript)
    await db_session.commit()
    await db_session.refresh(transcript)
    return transcript, asset, project_id


@patch("app.services.pipeline_runner.enqueue_content_intelligence_pipeline")
async def test_get_transcript(
    _mock_enqueue, client: AsyncClient, auth_headers: dict, db_session, test_user, mock_storage
) -> None:
    transcript, _, _ = await _seed_transcript(db_session, test_user)
    response = await client.get(
        f"/api/v1/transcripts/{transcript.id}", headers=auth_headers
    )
    assert response.status_code == 200
    body = response.json()
    assert body["content"] == "Hello world transcript"
    assert body["status"] == "completed"


@patch("app.services.pipeline_runner.enqueue_content_intelligence_pipeline")
async def test_list_transcripts_by_project(
    _mock_enqueue, client: AsyncClient, auth_headers: dict, db_session, test_user
) -> None:
    transcript, _, project_id = await _seed_transcript(db_session, test_user)
    response = await client.get(
        f"/api/v1/transcripts/project/{project_id}", headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["id"] == str(transcript.id)


@patch("app.services.pipeline_runner.enqueue_content_intelligence_pipeline")
async def test_delete_transcript(
    _mock_enqueue, client: AsyncClient, auth_headers: dict, db_session, test_user
) -> None:
    transcript, _, _ = await _seed_transcript(db_session, test_user)
    response = await client.delete(
        f"/api/v1/transcripts/{transcript.id}", headers=auth_headers
    )
    assert response.status_code == 204

    get_response = await client.get(
        f"/api/v1/transcripts/{transcript.id}", headers=auth_headers
    )
    assert get_response.status_code == 404
