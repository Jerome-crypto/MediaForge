"""Integration tests for knowledge API."""
from __future__ import annotations

import json
import uuid
from unittest.mock import patch

from httpx import AsyncClient

from app.models.asset import AssetType
from app.models.knowledge import (
    AudienceProfile,
    ContentIntentRecord,
    Insight,
    KeyTakeaway,
    KnowledgeEntity,
    KnowledgeKeyword,
    KnowledgeRecord,
    KnowledgeStatus,
    KnowledgeTopic,
    Quote,
)
from app.models.transcript import Transcript, TranscriptStatus
from app.repositories.asset import AssetRepository
from app.repositories.project import ProjectRepository


async def _seed_knowledge(db_session, test_user):
    project = await ProjectRepository(db_session).create(
        owner_id=test_user.id, title="Knowledge Project"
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
        status=TranscriptStatus.COMPLETED.value,
        progress_percent=100,
    )
    db_session.add(transcript)
    await db_session.flush()

    record = KnowledgeRecord(
        asset_id=asset.id,
        project_id=project.id,
        transcript_id=transcript.id,
        short_summary="Short summary.",
        medium_summary="Medium summary about entrepreneurship.",
        detailed_summary="Detailed summary " * 10,
        sentiment="positive",
        content_type="podcast",
        language="en",
        complexity_level="intermediate",
        audience_level="beginner",
        status=KnowledgeStatus.COMPLETED.value,
        progress_percent=100,
    )
    db_session.add(record)
    await db_session.flush()

    db_session.add(AudienceProfile(knowledge_record_id=record.id, audience_type="business"))
    db_session.add(ContentIntentRecord(knowledge_record_id=record.id, primary_intent="educate"))
    db_session.add(KnowledgeKeyword(knowledge_record_id=record.id, keyword="entrepreneurship", rank=1))
    db_session.add(KnowledgeTopic(knowledge_record_id=record.id, topic="Business Development", is_primary=True))
    db_session.add(
        KnowledgeEntity(
            knowledge_record_id=record.id, entity_type="person", name="Jane Doe"
        )
    )
    db_session.add(KeyTakeaway(knowledge_record_id=record.id, takeaway="Growth is key", rank=1))
    db_session.add(
        Insight(knowledge_record_id=record.id, insight_type="action_item", content="Follow up", rank=1)
    )
    db_session.add(
        Quote(knowledge_record_id=record.id, quote_text="Innovation drives success", speaker="Host", rank=1)
    )
    await db_session.commit()
    await db_session.refresh(record)
    return record, asset, project, transcript


@patch("app.services.pipeline_runner.enqueue_content_intelligence_pipeline")
async def test_get_knowledge_by_id(
    _mock, client: AsyncClient, auth_headers: dict, db_session, test_user
) -> None:
    record, _, _, _ = await _seed_knowledge(db_session, test_user)
    response = await client.get(f"/api/v1/knowledge/{record.id}", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["short_summary"] == "Short summary."
    assert body["audience_profile"]["audience_type"] == "business"
    assert body["content_intent"]["primary_intent"] == "educate"
    assert len(body["keywords"]) == 1
    assert len(body["quotes"]) == 1


@patch("app.services.pipeline_runner.enqueue_content_intelligence_pipeline")
async def test_get_knowledge_by_asset(
    _mock, client: AsyncClient, auth_headers: dict, db_session, test_user
) -> None:
    record, asset, _, _ = await _seed_knowledge(db_session, test_user)
    response = await client.get(f"/api/v1/knowledge/asset/{asset.id}", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["id"] == str(record.id)


@patch("app.services.pipeline_runner.enqueue_content_intelligence_pipeline")
async def test_list_knowledge_by_project(
    _mock, client: AsyncClient, auth_headers: dict, db_session, test_user
) -> None:
    record, _, project, _ = await _seed_knowledge(db_session, test_user)
    response = await client.get(
        f"/api/v1/knowledge/project/{project.id}", headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["total"] == 1


@patch("app.services.pipeline_runner.enqueue_content_intelligence_pipeline")
async def test_regenerate_summary(
    _mock, client: AsyncClient, auth_headers: dict, db_session, test_user
) -> None:
    record, _, _, transcript = await _seed_knowledge(db_session, test_user)

    with patch(
        "app.services.knowledge.KnowledgeGenerationService.regenerate_summary",
        return_value={
            "short_summary": "New short.",
            "medium_summary": "New medium.",
            "detailed_summary": "New detailed.",
        },
    ):
        response = await client.post(
            f"/api/v1/knowledge/{record.id}/regenerate",
            headers=auth_headers,
            json={"components": ["summary"]},
        )
    assert response.status_code == 200
    assert response.json()["short_summary"] == "New short."
