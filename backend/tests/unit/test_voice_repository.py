"""Unit tests for voice/narration repository."""
from __future__ import annotations

import pytest

from app.ai.voice.schemas import NarrationGenerationResult, StoredAudioAsset
from app.repositories.voice import NarrationRepository, VoiceRepository


@pytest.mark.asyncio
async def test_voice_repository_seeds_defaults(db_session):
    repo = VoiceRepository(db_session)
    voices = await repo.list_active()
    assert len(voices) >= 7
    assert any(v.profile_type == "professional_narrator" for v in voices)


@pytest.mark.asyncio
async def test_narration_repository_create_and_save(db_session, test_user):
    from app.models.project import Project

    project = Project(owner_id=test_user.id, title="Voice Repo")
    db_session.add(project)
    await db_session.flush()

    voice_repo = VoiceRepository(db_session)
    voices = await voice_repo.list_active()
    voice = voices[0]

    repo = NarrationRepository(db_session)
    narration = await repo.create_pending(
        project_id=project.id,
        voice_id=voice.id,
        source_type="custom_text",
        narration_style="normal",
        source_text="Narration text for testing.",
    )
    result = NarrationGenerationResult(
        source_text="Narration text for testing.",
        assets=[
            StoredAudioAsset(
                format="wav",
                storage_path=f"{project.id}/{narration.id}/narration.wav",
                duration_seconds=3.5,
                file_size=2048,
                content_type="audio/wav",
            )
        ],
    )
    await repo.save_generation(narration, result, voice.id)
    loaded = await repo.get_by_id_for_owner(narration.id, test_user.id)
    assert loaded is not None
    assert loaded.status == "completed"
    assert len(loaded.audio_assets) == 1
