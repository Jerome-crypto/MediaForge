"""Unit tests for narration runner."""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

from app.ai.voice.schemas import NarrationGenerationResult, StoredAudioAsset
from app.models.voice import Narration, Voice
from app.services.narration_runner import NarrationRunner


@patch("app.services.narration_runner.sync_session_scope")
@patch("app.services.narration_runner.NarrationEngine")
def test_narration_runner_success(mock_engine_cls, mock_scope):
    narration_id = uuid.uuid4()
    voice_id = uuid.uuid4()
    record = Narration(
        id=narration_id,
        project_id=uuid.uuid4(),
        voice_id=voice_id,
        source_type="custom_text",
        narration_style="normal",
        source_text="Narration body",
        status="pending",
        progress_percent=0,
    )
    record.jobs = []
    voice = Voice(
        id=voice_id,
        name="Narrator",
        language="en",
        gender="male",
        description="Test",
        engine="kokoro",
        engine_voice_id="am_adam",
        profile_type="professional_narrator",
        status="active",
    )

    session = MagicMock()
    mock_scope.return_value.__enter__.return_value = session

    narration_repo = MagicMock()
    voice_repo = MagicMock()
    narration_repo.get_by_id_sync.return_value = record
    voice_repo.get_by_id_sync.return_value = voice

    with (
        patch("app.services.narration_runner.NarrationRepository", return_value=narration_repo),
        patch("app.services.narration_runner.VoiceRepository", return_value=voice_repo),
    ):
        mock_engine_cls.return_value.generate_narration = AsyncMock(
            return_value=NarrationGenerationResult(
                source_text="Narration body",
                assets=[
                    StoredAudioAsset(
                        format="wav",
                        storage_path="p/n/out.wav",
                        duration_seconds=1.0,
                        file_size=50,
                        content_type="audio/wav",
                    )
                ],
            )
        )
        NarrationRunner().run_generation(str(narration_id), output_formats=["wav"])

    narration_repo.mark_processing_sync.assert_called_once()
    narration_repo.save_generation_sync.assert_called_once()
