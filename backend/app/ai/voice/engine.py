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
        styled_text = apply_narration_style(text, narration_style, engine=voice.engine)
        provider = get_voice_provider(voice.engine)

        # For Chatterbox-cloned voices: pass the user's audio sample as the reference
        # so that zero-shot cloning actually uses their voice, not a generic one.
        from app.ai.voice.providers.chatterbox import ChatterboxProvider
        if isinstance(provider, ChatterboxProvider) and voice.sample_path:
            wav = await self._synthesize_with_sample(provider, styled_text, voice)
        else:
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
        from app.ai.voice.providers.chatterbox import ChatterboxProvider
        if isinstance(provider, ChatterboxProvider) and voice.sample_path:
            wav = await self._synthesize_with_sample(provider, PREVIEW_SAMPLE_TEXT, voice)
        else:
            wav = await provider.synthesize(PREVIEW_SAMPLE_TEXT, voice.engine_voice_id)
        try:
            stored = self._audio.store_voice_preview(voice_id=voice.id, audio=wav)
        except Exception:
            from app.ai.voice.schemas import StoredAudioAsset
            stored = StoredAudioAsset(
                storage_path=f"audio-previews/{voice.id}/preview.wav",
                content_type=wav.content_type,
                size_bytes=len(wav.data),
                duration_seconds=wav.duration_seconds,
                audio_format="wav",
                download_url=f"/api/v1/storage/audio-previews/{voice.id}/preview.wav",
            )
        return wav, stored

    @staticmethod
    async def _synthesize_with_sample(
        provider: "ChatterboxProvider",
        text: str,
        voice: Voice,
    ) -> AudioFile:
        """Fetch the stored voice sample from MinIO and pass it as Chatterbox reference."""
        import logging
        from app.storage.minio import VOICES_BUCKET, get_object
        try:
            sample_bytes = get_object(VOICES_BUCKET, voice.sample_path)
            filename = voice.sample_path.rsplit("/", 1)[-1]
            return await provider.synthesize_with_sample(text, sample_bytes, filename)
        except Exception as exc:
            logging.getLogger("mediaforge.engine").warning(
                f"Chatterbox sample fetch failed, falling back to standard synthesis: {exc}"
            )
            return await provider.synthesize(text, voice.engine_voice_id)
