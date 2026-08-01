"""Narration generation engine."""
from __future__ import annotations

import uuid

from app.ai.voice.audio_generation.service import AudioGenerationService
from app.ai.voice.context import PREVIEW_SAMPLE_TEXT, apply_narration_style
from app.ai.voice.providers import get_voice_provider
from app.ai.voice.schemas import AudioFile, NarrationGenerationResult, StoredAudioAsset
from app.models.voice import Voice


class NarrationEngine:
    def __init__(self, audio_service: AudioGenerationService | None = None) -> None:
        self._audio = audio_service or AudioGenerationService()

    async def generate_narration(
        self,
        *,
        voice: Voice,
        text: str,
        narration_style: str,
        project_id: uuid.UUID,
        narration_id: uuid.UUID,
        output_formats: list[str] | None = None,
    ) -> NarrationGenerationResult:
        styled_text = apply_narration_style(text, narration_style)
        provider = get_voice_provider(voice.engine)
        wav = await provider.synthesize(styled_text, voice.engine_voice_id)

        formats = output_formats or ["wav", "mp3"]
        assets: list[StoredAudioAsset] = []
        for fmt in formats:
            asset = self._audio.store_narration_asset(
                project_id=project_id,
                narration_id=narration_id,
                audio=wav,
                audio_format=fmt,
            )
            assets.append(asset)
        return NarrationGenerationResult(source_text=styled_text, assets=assets)

    async def generate_preview(self, voice: Voice) -> tuple[AudioFile, StoredAudioAsset]:
        provider = get_voice_provider(voice.engine)
        wav = await provider.synthesize(PREVIEW_SAMPLE_TEXT, voice.engine_voice_id)
        stored = self._audio.store_voice_preview(voice_id=voice.id, audio=wav)
        return wav, stored
