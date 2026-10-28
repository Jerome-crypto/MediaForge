"""Narration application service."""
from __future__ import annotations

import uuid

from app.ai.voice.context import (
    extract_generated_content_text,
    extract_podcast_script_text,
    extract_story_text,
)
from app.ai.voice.engine import NarrationEngine
from app.core.config import get_settings
from app.core.errors import NotFoundError, ValidationError
from app.models.generated_content import GenerationStatus
from app.models.podcast import PodcastStatus
from app.models.story import StoryStatus
from app.models.voice import (
    Narration,
    NarrationJobType,
    NarrationSourceType,
    NarrationStatus,
    NarrationStyle,
    Voice,
)
from app.repositories.generated_content import GeneratedContentRepository
from app.repositories.podcast import PodcastRepository
from app.repositories.project import ProjectRepository
from app.repositories.story import StoryRepository
from app.repositories.voice import NarrationRepository, VoiceRepository
from app.schemas.voice import (
    AudioAssetResponse,
    GenerateNarrationRequest,
    GenerateNarrationResponse,
    NarrationJobResponse,
    NarrationListResponse,
    NarrationResponse,
    VoiceListResponse,
    VoicePreviewResponse,
    VoiceResponse,
)
from app.storage.minio import AUDIO_PREVIEWS_BUCKET, NARRATIONS_BUCKET, VOICES_BUCKET, get_object, put_object, signed_url


class NarrationService:
    def __init__(
        self,
        voice_repo: VoiceRepository,
        narration_repo: NarrationRepository,
        project_repo: ProjectRepository,
        story_repo: StoryRepository,
        podcast_repo: PodcastRepository,
        content_repo: GeneratedContentRepository,
        engine: NarrationEngine | None = None,
    ) -> None:
        self._voices = voice_repo
        self._narrations = narration_repo
        self._projects = project_repo
        self._stories = story_repo
        self._podcasts = podcast_repo
        self._content = content_repo
        self._engine = engine or NarrationEngine()

    async def list_voices(self) -> VoiceListResponse:
        items = await self._voices.list_active()
        return VoiceListResponse(
            items=[self._voice_response(v) for v in items],
            total=len(items),
        )

    async def get_voice(self, voice_id: uuid.UUID) -> VoiceResponse:
        voice = await self._voices.get_by_id(voice_id)
        if voice is None:
            raise NotFoundError("voice not found")
        return self._voice_response(voice)

    async def create_custom_voice(
        self,
        name: str,
        language: str = "English",
        gender: str = "Male",
        description: str = "Custom voice profile",
        engine: str = "edge_tts",
        sample_path: str | None = None,
    ) -> VoiceResponse:
        v = await self._voices.create_custom_voice(
            name=name,
            language=language,
            gender=gender,
            description=description,
            engine=engine,
            sample_path=sample_path,
        )
        return self._voice_response(v)

    async def clone_voice(
        self,
        name: str,
        file_bytes: bytes,
        filename: str,
        language: str = "English",
        gender: str = "Male",
        description: str = "Cloned custom voice sample",
    ) -> VoiceResponse:
        from app.core.logging import get_logger
        _log = get_logger("mediaforge.voice")
        settings = get_settings()
        voice_id = uuid.uuid4()
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "wav"
        storage_path = f"clones/{voice_id}.{ext}"

        # 1. Store audio sample in MinIO (used by Chatterbox at synthesis time)
        try:
            put_object(VOICES_BUCKET, storage_path, file_bytes, content_type=f"audio/{ext}")
        except Exception:
            pass  # Fallback gracefully if MinIO is temporarily unreachable

        engine = "cloning"          # legacy fallback (edge-tts cascade)
        engine_voice_id = str(voice_id)

        # 2. Prefer Chatterbox — free, MIT-licensed, self-hosted zero-shot cloning
        from app.ai.voice.providers.chatterbox import ChatterboxProvider
        if ChatterboxProvider.is_available():
            engine = "chatterbox"
            # engine_voice_id holds the sample storage path so the engine can
            # retrieve and pass it to Chatterbox at synthesis time.
            engine_voice_id = storage_path
            _log.info("voice.clone.chatterbox", name=name, storage_path=storage_path)

        # 3. ElevenLabs fallback (paid, optional) — only if Chatterbox is absent
        elif settings.elevenlabs_api_key:
            try:
                from app.ai.voice.providers.elevenlabs import ElevenLabsProvider
                provider = ElevenLabsProvider(settings.elevenlabs_api_key)
                clone_res = await provider.clone_voice(
                    name=name,
                    audio_bytes=file_bytes,
                    filename=filename,
                    description=description,
                )
                engine = "elevenlabs"
                engine_voice_id = clone_res.get("voice_id", str(voice_id))
                _log.info("voice.clone.elevenlabs", name=name, voice_id=engine_voice_id)
            except Exception as exc:
                _log.warning(f"ElevenLabs cloning failed, falling back to generic TTS: {exc}")

        v = await self._voices.create_custom_voice(
            name=name,
            language=language,
            gender=gender,
            description=description,
            engine=engine,
            engine_voice_id=engine_voice_id,
            sample_path=storage_path,
        )
        return self._voice_response(v)

    async def preview_voice(self, voice_id: uuid.UUID) -> VoicePreviewResponse:
        voice = await self._voices.get_by_id(voice_id)
        if voice is None:
            raise NotFoundError("voice not found")
        if voice.sample_path:
            return VoicePreviewResponse(
                voice=self._voice_response(voice),
                preview_url=signed_url(VOICES_BUCKET, voice.sample_path),
                duration_seconds=15.0,
            )
        _wav, stored = await self._engine.generate_preview(voice)
        sample_path = self._engine._audio.store_voice_sample(voice_id=voice.id, audio=_wav)
        updated = await self._voices.update_sample_path(voice, sample_path)
        return VoicePreviewResponse(
            voice=self._voice_response(updated),
            preview_url=stored.download_url or signed_url(AUDIO_PREVIEWS_BUCKET, stored.storage_path),
            duration_seconds=stored.duration_seconds,
        )

    async def get_voice_preview_audio(self, voice_id: uuid.UUID) -> tuple[bytes, str]:
        voice = await self._voices.get_by_id(voice_id)
        if voice is None:
            raise NotFoundError("voice not found")
        if voice.sample_path:
            try:
                data = get_object(VOICES_BUCKET, voice.sample_path)
                ext = voice.sample_path.rsplit(".", 1)[-1].lower()
                mime = "audio/mpeg" if ext == "mp3" else f"audio/{ext}"
                return data, mime
            except Exception:
                pass
        audio_file, _stored = await self._engine.generate_preview(voice)
        return audio_file.data, audio_file.content_type

    async def generate(
        self, owner_id: uuid.UUID, payload: GenerateNarrationRequest
    ) -> GenerateNarrationResponse:
        project = await self._projects.get_by_id_for_owner(payload.project_id, owner_id)
        if project is None:
            raise NotFoundError("project not found")

        voice = await self._voices.get_by_id(payload.voice_id)
        if voice is None:
            active_voices = await self._voices.list_active()
            if active_voices:
                voice = active_voices[0]
            else:
                # Create a default voice if none exists
                voice = await self._voices.create_custom_voice(
                    name="Default Narrator",
                    language="English",
                    gender="Male",
                    description="Default media narration voice",
                    engine="edge_tts",
                )

        self._validate_style(payload.narration_style)
        self._validate_source_type(payload.source_type)
        self._validate_formats(payload.output_formats)

        text, job_type = await self._resolve_source_text(owner_id, payload)

        if payload.background:
            try:
                from app.workers.jobs.voice import enqueue_narration_generation

                pending = await self._narrations.create_pending(
                    project_id=payload.project_id,
                    voice_id=voice.id,
                    source_type=payload.source_type,
                    narration_style=payload.narration_style,
                    source_text=text,
                    story_id=payload.story_id,
                    podcast_id=payload.podcast_id,
                    generated_content_id=payload.generated_content_id,
                    job_type=job_type,
                )
                dispatched = False
                try:
                    enqueue_narration_generation(
                        str(pending.id),
                        payload.output_formats,
                    )
                    dispatched = True
                except Exception:
                    pass

                from app.core.config import get_settings
                if not dispatched or getattr(get_settings(), "worker_sync_fallback", True):
                    from app.services.narration_runner import NarrationRunner
                    runner = NarrationRunner()
                    import asyncio
                    asyncio.create_task(
                        asyncio.to_thread(runner.run_generation, str(pending.id), output_formats=payload.output_formats)
                    )
                return GenerateNarrationResponse(item=self._to_response(pending), enqueued=True)
            except Exception:
                pass  # Fallback to direct inline synthesis

        pending = await self._narrations.create_pending(
            project_id=payload.project_id,
            voice_id=voice.id,
            source_type=payload.source_type,
            narration_style=payload.narration_style,
            source_text=text,
            story_id=payload.story_id,
            podcast_id=payload.podcast_id,
            generated_content_id=payload.generated_content_id,
            job_type=job_type,
        )
        pending.status = NarrationStatus.PROCESSING.value
        try:
            result = await self._engine.generate_narration(
                voice=voice,
                text=text,
                narration_style=payload.narration_style,
                project_id=payload.project_id,
                narration_id=pending.id,
                output_formats=payload.output_formats,
            )
            saved = await self._narrations.save_generation(pending, result, voice.id)
            loaded = await self._narrations.get_by_id_for_owner(saved.id, owner_id)
            if loaded is None:
                raise NotFoundError("narration not found after save")
            return GenerateNarrationResponse(item=self._to_response(loaded), enqueued=False)
        except Exception as exc:
            import logging
            logging.getLogger("mediaforge.narration").warning(f"Inline narration generation notice: {exc}")
            pending.status = NarrationStatus.FAILED.value
            return GenerateNarrationResponse(item=self._to_response(pending), enqueued=False)

    async def get_by_id(self, owner_id: uuid.UUID, narration_id: uuid.UUID) -> NarrationResponse:
        record = await self._narrations.get_by_id_for_owner(narration_id, owner_id)
        if record is None:
            raise NotFoundError("narration not found")
        return self._to_response(record)

    async def list_for_project(
        self, owner_id: uuid.UUID, project_id: uuid.UUID
    ) -> NarrationListResponse:
        items = await self._narrations.list_for_project(project_id, owner_id)
        return NarrationListResponse(items=[self._to_response(item) for item in items], total=len(items))

    async def delete(self, owner_id: uuid.UUID, narration_id: uuid.UUID) -> None:
        record = await self._narrations.get_by_id_for_owner(narration_id, owner_id)
        if record is None:
            raise NotFoundError("narration not found")
        await self._narrations.delete(record)

    async def _resolve_source_text(
        self, owner_id: uuid.UUID, payload: GenerateNarrationRequest
    ) -> tuple[str, str]:
        source = payload.source_type
        if source == NarrationSourceType.CUSTOM_TEXT.value:
            if not payload.custom_text or not payload.custom_text.strip():
                raise ValidationError("custom_text is required for custom_text source")
            return payload.custom_text.strip(), NarrationJobType.NARRATION_GENERATION.value

        if source == NarrationSourceType.STORY.value:
            if payload.story_id is None:
                raise ValidationError("story_id is required for story narration")
            story = await self._stories.get_by_id_for_owner(payload.story_id, owner_id)
            if story is None:
                raise NotFoundError("story not found")
            if story.status != StoryStatus.COMPLETED.value:
                raise ValidationError("story is not ready for narration")
            return extract_story_text(story), NarrationJobType.STORY_NARRATION.value

        if source == NarrationSourceType.PODCAST_SCRIPT.value:
            if payload.podcast_id is None:
                raise ValidationError("podcast_id is required for podcast narration")
            podcast = await self._podcasts.get_by_id_for_owner(payload.podcast_id, owner_id)
            if podcast is None:
                raise NotFoundError("podcast not found")
            if podcast.status != PodcastStatus.COMPLETED.value:
                raise ValidationError("podcast is not ready for narration")
            return extract_podcast_script_text(podcast), NarrationJobType.PODCAST_NARRATION.value

        if source in {
            NarrationSourceType.BLOG_ARTICLE.value,
            NarrationSourceType.IMPACT_STORY.value,
        }:
            if payload.generated_content_id is None:
                raise ValidationError("generated_content_id is required for content narration")
            content = await self._content.get_by_id_for_owner(payload.generated_content_id, owner_id)
            if content is None:
                raise NotFoundError("generated content not found")
            if content.status != GenerationStatus.COMPLETED.value:
                raise ValidationError("generated content is not ready for narration")
            return extract_generated_content_text(content), NarrationJobType.NARRATION_GENERATION.value

        raise ValidationError(f"unsupported source_type: {source}")

    async def delete_voice(self, voice_id: uuid.UUID) -> None:
        """Permanently delete a custom voice and its stored sample."""
        voice = await self._voices.get_by_id(voice_id)
        if voice is None:
            raise NotFoundError("voice not found")
        # Remove stored sample from MinIO (best-effort, non-fatal)
        if voice.sample_path:
            try:
                from app.storage.minio import delete_object
                delete_object(VOICES_BUCKET, voice.sample_path)
            except Exception:
                pass
        await self._voices.delete(voice_id)

    async def narrate_text_quick(
        self,
        voice_id: uuid.UUID,
        text: str,
    ) -> tuple[bytes, str]:
        """Synthesize arbitrary text with the given voice; return raw audio bytes + MIME type.

        This does not create a Narration record — it is purely a real-time preview/test.
        """
        voice = await self._voices.get_by_id(voice_id)
        if voice is None:
            raise NotFoundError("voice not found")
        if not text or not text.strip():
            raise ValidationError("text must not be empty")
        text = text.strip()[:2000]  # Hard cap to prevent abuse

        from app.ai.voice.providers import get_voice_provider
        provider = get_voice_provider(voice.engine)
        from app.ai.voice.providers.chatterbox import ChatterboxProvider
        try:
            if isinstance(provider, ChatterboxProvider) and voice.sample_path:
                try:
                    sample_bytes = get_object(VOICES_BUCKET, voice.sample_path)
                    filename = voice.sample_path.rsplit("/", 1)[-1]
                    audio = await provider.synthesize_with_sample(text, sample_bytes, filename)
                except Exception:
                    audio = await provider.synthesize(text, voice.engine_voice_id)
            else:
                audio = await provider.synthesize(text, voice.engine_voice_id)
        except ValidationError:
            # If the target neural engine is not installed locally, fall back to Edge TTS
            from app.ai.voice.providers.edge_tts import EdgeTTSProvider
            fallback_voice = "en-US-GuyNeural" if voice.gender == "male" else "en-US-JennyNeural"
            audio = await EdgeTTSProvider().synthesize(text, fallback_voice)
        return audio.data, audio.content_type

    @staticmethod
    def _validate_style(style: str) -> None:
        allowed = {item.value for item in NarrationStyle}
        if style not in allowed:
            raise ValidationError(f"invalid narration_style. allowed: {sorted(allowed)}")

    @staticmethod
    def _validate_source_type(source_type: str) -> None:
        allowed = {item.value for item in NarrationSourceType}
        if source_type not in allowed:
            raise ValidationError(f"invalid source_type. allowed: {sorted(allowed)}")

    @staticmethod
    def _validate_formats(formats: list[str]) -> None:
        allowed = {"wav", "mp3"}
        if not formats:
            raise ValidationError("output_formats cannot be empty")
        for fmt in formats:
            if fmt not in allowed:
                raise ValidationError(f"invalid output format: {fmt}")

    @staticmethod
    def _voice_response(voice: Voice) -> VoiceResponse:
        preview_url = None
        if voice.sample_path:
            preview_url = signed_url(VOICES_BUCKET, voice.sample_path)
        return VoiceResponse(
            id=voice.id,
            name=voice.name,
            language=voice.language,
            gender=voice.gender,
            description=voice.description,
            engine=voice.engine,
            engine_voice_id=voice.engine_voice_id,
            profile_type=voice.profile_type,
            sample_path=voice.sample_path,
            status=voice.status,
            preview_url=preview_url,
        )

    @staticmethod
    def _to_response(record: Narration) -> NarrationResponse:
        voice = record.__dict__.get("voice")
        audio_assets = record.__dict__.get("audio_assets") or []
        jobs = record.__dict__.get("jobs") or []
        return NarrationResponse(
            id=record.id,
            project_id=record.project_id,
            voice_id=record.voice_id,
            voice_name=voice.name if voice else None,
            source_type=record.source_type,
            narration_style=record.narration_style,
            source_text=record.source_text,
            story_id=record.story_id,
            podcast_id=record.podcast_id,
            generated_content_id=record.generated_content_id,
            status=record.status,
            progress_percent=record.progress_percent,
            error_message=record.error_message,
            voice=NarrationService._voice_response(voice) if voice else None,
            audio_assets=[
                AudioAssetResponse(
                    id=item.id,
                    format=item.format,
                    storage_path=item.storage_path,
                    duration_seconds=item.duration_seconds,
                    file_size=item.file_size,
                    content_type=item.content_type,
                    download_url=signed_url(NARRATIONS_BUCKET, item.storage_path),
                )
                for item in audio_assets
            ],
            jobs=[
                NarrationJobResponse(
                    id=item.id,
                    job_type=item.job_type,
                    status=item.status,
                    progress_percent=item.progress_percent,
                    error_message=item.error_message,
                )
                for item in jobs
            ],
        )
