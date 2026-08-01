"""Unit tests for narration service helpers."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.ai.voice.schemas import AudioFile, NarrationGenerationResult, StoredAudioAsset
from app.models.voice import Voice
from app.services.narration import NarrationService


@pytest.mark.asyncio
async def test_narration_service_custom_text_generation():
    voice = Voice(
        id=uuid.uuid4(),
        name="Professional Narrator",
        language="en",
        gender="male",
        description="Test",
        engine="kokoro",
        engine_voice_id="am_adam",
        profile_type="professional_narrator",
        status="active",
    )
    voice_repo = AsyncMock()
    voice_repo.get_by_id = AsyncMock(return_value=voice)
    narration_repo = AsyncMock()
    project_repo = AsyncMock()
    project_repo.get_by_id_for_owner = AsyncMock(return_value=MagicMock(id=uuid.uuid4()))
    story_repo = AsyncMock()
    podcast_repo = AsyncMock()
    content_repo = AsyncMock()

    pending = MagicMock()
    pending.id = uuid.uuid4()
    pending.project_id = uuid.uuid4()
    pending.voice_id = voice.id
    pending.source_type = "custom_text"
    pending.narration_style = "formal"
    pending.source_text = "Formal tone. Hello world."
    pending.story_id = None
    pending.podcast_id = None
    pending.generated_content_id = None
    pending.status = "completed"
    pending.progress_percent = 100
    pending.error_message = None
    pending.__dict__["voice"] = voice
    pending.__dict__["audio_assets"] = []
    pending.__dict__["jobs"] = []

    narration_repo.create_pending = AsyncMock(return_value=pending)
    async def _save(record, result, voice_id):
        record.status = "completed"
        record.progress_percent = 100
        return record

    narration_repo.save_generation = AsyncMock(side_effect=_save)
    narration_repo.get_by_id_for_owner = AsyncMock(return_value=pending)

    engine = MagicMock()
    engine.generate_narration = AsyncMock(
        return_value=NarrationGenerationResult(
            source_text="Formal tone. Hello world.",
            assets=[
                StoredAudioAsset(
                    format="wav",
                    storage_path="p/n/out.wav",
                    duration_seconds=2.0,
                    file_size=100,
                    content_type="audio/wav",
                )
            ],
        )
    )

    service = NarrationService(
        voice_repo,
        narration_repo,
        project_repo,
        story_repo,
        podcast_repo,
        content_repo,
        engine=engine,
    )

    with patch("app.services.narration.signed_url", return_value="https://minio.test/signed"):
        response = await service.generate(
            uuid.uuid4(),
            MagicMock(
                project_id=pending.project_id,
                voice_id=voice.id,
                source_type="custom_text",
                narration_style="formal",
                custom_text="Hello world.",
                output_formats=["wav"],
                background=False,
                story_id=None,
                podcast_id=None,
                generated_content_id=None,
            ),
        )

    assert response.enqueued is False
    assert response.item.status == "completed"
    engine.generate_narration.assert_awaited_once()
