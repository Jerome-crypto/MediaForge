"""Integration tests for content intelligence API."""
from __future__ import annotations

import uuid
from unittest.mock import patch

from httpx import AsyncClient

from app.models.asset import AssetType
from app.models.content_intelligence import (
    ContentIntelligence,
    EntityMention,
    IntelligenceStatus,
    Keyword,
    Topic,
)
from app.models.transcript import Transcript, TranscriptStatus
from app.repositories.asset import AssetRepository
from app.repositories.project import ProjectRepository


async def _seed_intelligence(db_session, test_user):
    project = await ProjectRepository(db_session).create(
        owner_id=test_user.id, title="Intelligence Project"
    )
    asset = await AssetRepository(db_session).create(
        project_id=project.id,
        file_name="podcast.mp3",
        original_filename="podcast.mp3",
        file_type=AssetType.AUDIO,
        mime_type="audio/mpeg",
        storage_path=f"{project.id}/podcast.mp3",
        size=2048,
    )
    transcript = Transcript(
        asset_id=asset.id,
        project_id=project.id,
        language="en",
        content="Podcast about entrepreneurship and startups.",
        word_count=6,
        duration=300.0,
        confidence_score=0.9,
        status=TranscriptStatus.COMPLETED.value,
        progress_percent=100,
    )
    db_session.add(transcript)
    await db_session.flush()

    record = ContentIntelligence(
        asset_id=asset.id,
        project_id=project.id,
        transcript_id=transcript.id,
        summary="A podcast about entrepreneurship.",
        sentiment="positive",
        content_type="podcast",
        language="en",
        estimated_read_time=1,
        status=IntelligenceStatus.COMPLETED.value,
    )
    db_session.add(record)
    await db_session.flush()

    db_session.add(Keyword(content_intelligence_id=record.id, keyword="entrepreneurship", rank=1))
    db_session.add(Keyword(content_intelligence_id=record.id, keyword="startup", rank=2))
    db_session.add(Topic(content_intelligence_id=record.id, topic="Business Development", is_primary=True))
    db_session.add(
        EntityMention(
            content_intelligence_id=record.id,
            entity_type="person",
            name="Jane Doe",
            context="host",
        )
    )
    await db_session.commit()
    await db_session.refresh(record)
    return record, asset, project


@patch("app.services.pipeline_runner.enqueue_content_intelligence_pipeline")
async def test_get_asset_intelligence(
    _mock_enqueue, client: AsyncClient, auth_headers: dict, db_session, test_user
) -> None:
    record, asset, _ = await _seed_intelligence(db_session, test_user)
    response = await client.get(
        f"/api/v1/intelligence/asset/{asset.id}", headers=auth_headers
    )
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == str(record.id)
    assert body["summary"] == "A podcast about entrepreneurship."
    assert len(body["keywords"]) == 2
    assert body["topics"][0]["topic"] == "Business Development"
    assert body["entities"][0]["name"] == "Jane Doe"


@patch("app.services.pipeline_runner.enqueue_content_intelligence_pipeline")
async def test_get_project_intelligence(
    _mock_enqueue, client: AsyncClient, auth_headers: dict, db_session, test_user
) -> None:
    record, _, project = await _seed_intelligence(db_session, test_user)
    response = await client.get(
        f"/api/v1/intelligence/project/{project.id}", headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["id"] == str(record.id)


@patch("app.services.pipeline_runner.enqueue_content_intelligence_pipeline")
async def test_intelligence_not_found(
    _mock_enqueue, client: AsyncClient, auth_headers: dict
) -> None:
    response = await client.get(
        f"/api/v1/intelligence/asset/{uuid.uuid4()}", headers=auth_headers
    )
    assert response.status_code == 404
