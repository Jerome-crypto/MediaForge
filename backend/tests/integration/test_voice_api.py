"""Integration tests for voice studio API."""
from __future__ import annotations

import struct
import uuid
import wave
from io import BytesIO
from unittest.mock import AsyncMock, patch

from httpx import AsyncClient

from app.ai.storytelling.schemas import StoryGenerationResult, StoryScoreResult, StoryVersionResult
from app.ai.voice.schemas import AudioFile, NarrationGenerationResult, StoredAudioAsset
from app.models.asset import AssetType
from app.models.knowledge import KnowledgeRecord, KnowledgeStatus
from app.models.transcript import Transcript, TranscriptStatus
from app.repositories.asset import AssetRepository
from app.repositories.project import ProjectRepository
from app.repositories.story import StoryRepository
from app.repositories.voice import VoiceRepository


def _fake_wav() -> bytes:
    buffer = BytesIO()
    with wave.open(buffer, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(22050)
        wf.writeframes(struct.pack("<h", 0) * 22050)
    return buffer.getvalue()


async def _seed_story(db_session, test_user):
    project = await ProjectRepository(db_session).create(owner_id=test_user.id, title="Voice API")
    asset = await AssetRepository(db_session).create(
        project_id=project.id,
        file_name="story.mp3",
        original_filename="story.mp3",
        file_type=AssetType.AUDIO,
        mime_type="audio/mpeg",
        storage_path=f"{project.id}/story.mp3",
        size=1024,
    )
    transcript = Transcript(
        asset_id=asset.id,
        project_id=project.id,
        language="en",
        content="Community success story with measurable outcomes.",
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
                StoryVersionResult(
                    version="long",
                    title="Impact Story",
                    content="This is a long narrated community impact story.",
                )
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
    return project, story


@patch("app.services.narration.signed_url", return_value="https://minio.test/signed")
@patch("app.ai.voice.engine.NarrationEngine.generate_narration", new_callable=AsyncMock)
async def test_story_to_narration(mock_generate, _mock_url, client: AsyncClient, db_session, auth_headers, test_user):
    project, story = await _seed_story(db_session, test_user)
    voice_repo = VoiceRepository(db_session)
    voices = await voice_repo.list_active()
    voice = voices[0]

    narration_id = uuid.uuid4()
    mock_generate.return_value = NarrationGenerationResult(
        source_text="This is a long narrated community impact story.",
        assets=[
            StoredAudioAsset(
                format="wav",
                storage_path=f"{project.id}/{narration_id}/narration.wav",
                duration_seconds=4.0,
                file_size=len(_fake_wav()),
                content_type="audio/wav",
            )
        ],
    )

    response = await client.post(
        "/api/v1/narration/generate",
        headers=auth_headers,
        json={
            "project_id": str(project.id),
            "voice_id": str(voice.id),
            "source_type": "story",
            "story_id": str(story.id),
            "narration_style": "inspirational",
            "output_formats": ["wav"],
            "background": False,
        },
    )
    assert response.status_code == 202
    body = response.json()
    assert body["enqueued"] is False
    assert body["item"]["status"] == "completed"
    assert len(body["item"]["audio_assets"]) == 1

    narration_id = body["item"]["id"]
    get_resp = await client.get(f"/api/v1/narration/{narration_id}", headers=auth_headers)
    assert get_resp.status_code == 200

    listed = await client.get(f"/api/v1/narration/project/{project.id}", headers=auth_headers)
    assert listed.status_code == 200
    assert listed.json()["total"] >= 1


@patch("app.ai.voice.audio_generation.service.put_object")
@patch("app.services.narration.signed_url", return_value="https://minio.test/preview")
@patch("app.services.narration.NarrationEngine.generate_preview", new_callable=AsyncMock)
async def test_voice_preview(
    mock_generate_preview, _mock_url, _mock_put, client: AsyncClient, db_session, auth_headers
):
    voice_repo = VoiceRepository(db_session)
    voices = await voice_repo.list_active()
    voice = voices[0]
    mock_generate_preview.return_value = (
        AudioFile(data=_fake_wav(), format="wav", duration_seconds=2.0, content_type="audio/wav"),
        StoredAudioAsset(
            format="preview",
            storage_path=f"{voice.id}/preview.wav",
            duration_seconds=2.0,
            file_size=100,
            content_type="audio/wav",
            download_url="https://minio.test/preview",
        ),
    )

    response = await client.post(f"/api/v1/voices/{voice.id}/preview", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["preview_url"] == "https://minio.test/preview"


async def test_list_voices(client: AsyncClient, db_session, auth_headers):
    response = await client.get("/api/v1/voices", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] >= 7


async def test_get_voice(client: AsyncClient, db_session, auth_headers):
    voice = (await VoiceRepository(db_session).list_active())[0]
    response = await client.get(f"/api/v1/voices/{voice.id}", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["id"] == str(voice.id)


@patch("app.workers.jobs.voice.enqueue_narration_generation")
async def test_narration_background_enqueue(
    mock_enqueue, client: AsyncClient, db_session, auth_headers, test_user
):
    project, story = await _seed_story(db_session, test_user)
    voice_repo = VoiceRepository(db_session)
    voice = (await voice_repo.list_active())[0]
    response = await client.post(
        "/api/v1/narration/generate",
        headers=auth_headers,
        json={
            "project_id": str(project.id),
            "voice_id": str(voice.id),
            "source_type": "story",
            "story_id": str(story.id),
            "background": True,
        },
    )
    assert response.status_code == 202
    assert response.json()["enqueued"] is True
    mock_enqueue.assert_called_once()


@patch("app.services.narration.signed_url", return_value="https://minio.test/signed")
@patch("app.services.narration.NarrationEngine.generate_narration", new_callable=AsyncMock)
async def test_delete_narration(mock_generate, _mock_url, client: AsyncClient, db_session, auth_headers, test_user):
    project, story = await _seed_story(db_session, test_user)
    voice = (await VoiceRepository(db_session).list_active())[0]
    mock_generate.return_value = NarrationGenerationResult(
        source_text="Story",
        assets=[
            StoredAudioAsset(
                format="wav",
                storage_path=f"{project.id}/n.wav",
                duration_seconds=1.0,
                file_size=10,
                content_type="audio/wav",
            )
        ],
    )
    created = await client.post(
        "/api/v1/narration/generate",
        headers=auth_headers,
        json={
            "project_id": str(project.id),
            "voice_id": str(voice.id),
            "source_type": "story",
            "story_id": str(story.id),
            "output_formats": ["wav"],
            "background": False,
        },
    )
    narration_id = created.json()["item"]["id"]
    deleted = await client.delete(f"/api/v1/narration/{narration_id}", headers=auth_headers)
    assert deleted.status_code == 204
    missing = await client.get(f"/api/v1/narration/{narration_id}", headers=auth_headers)
    assert missing.status_code == 404
