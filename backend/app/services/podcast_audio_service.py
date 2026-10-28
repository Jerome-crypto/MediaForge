"""Podcast audio generation service — orchestrates script → multi-voice audio episode."""
from __future__ import annotations

import asyncio
import uuid

from app.ai.podcast.audio_synthesizer import PodcastAudioResult, PodcastAudioSynthesizer
from app.core.errors import NotFoundError, ValidationError
from app.core.logging import get_logger
from app.models.podcast import PodcastStatus
from app.repositories.podcast import PodcastRepository

log = get_logger("mediaforge.services.podcast_audio")


class PodcastAudioService:
    """Generate real multi-voice audio episodes from podcast scripts."""

    def __init__(
        self,
        podcast_repo: PodcastRepository,
        synthesizer: PodcastAudioSynthesizer | None = None,
    ) -> None:
        self._podcasts = podcast_repo
        self._synthesizer = synthesizer or PodcastAudioSynthesizer()

    async def generate_audio(
        self,
        owner_id: uuid.UUID,
        podcast_id: uuid.UUID,
        *,
        voice_overrides: dict[str, str] | None = None,
        background_music_path: str | None = None,
    ) -> PodcastAudioResult:
        """Find the best script for a podcast, synthesize audio, and return the result.

        Raises NotFoundError if podcast or script not found.
        Raises ValidationError if podcast has no usable scripts.
        """
        # 1. Fetch podcast with scripts
        record = await self._podcasts.get_by_id(podcast_id)
        if record is None:
            raise NotFoundError("Podcast not found")

        # Verify ownership via project
        if not record.project_id:
            raise NotFoundError("Podcast has no associated project")

        # 2. Find the best script (prefer 'full_script' or longest script)
        scripts = record.scripts or []
        if not scripts:
            raise ValidationError("Podcast has no scripts to synthesize. Generate a script first.")

        # Prefer full_script type, fallback to longest available
        script_content = ""
        for script in scripts:
            if script.script_type == "full_script" and script.content:
                script_content = script.content
                break
        if not script_content:
            best_script = max(scripts, key=lambda s: len(s.content or ""))
            script_content = best_script.content or ""

        if not script_content.strip():
            raise ValidationError("Podcast script is empty. Regenerate the script first.")

        log.info(
            "podcast_audio.generating",
            podcast_id=str(podcast_id),
            script_length=len(script_content),
        )

        # 3. Synthesize audio
        result = await self._synthesizer.synthesize_episode(
            script_content=script_content,
            project_id=record.project_id,
            podcast_id=podcast_id,
            voice_overrides=voice_overrides,
            background_music_path=background_music_path,
        )

        log.info(
            "podcast_audio.complete",
            podcast_id=str(podcast_id),
            duration=result.duration_seconds,
            segments=result.segments_rendered,
        )

        return result

    def generate_audio_sync(
        self,
        podcast_id: uuid.UUID,
        project_id: uuid.UUID,
        script_content: str,
        *,
        voice_overrides: dict[str, str] | None = None,
        background_music_path: str | None = None,
    ) -> PodcastAudioResult:
        """Synchronous wrapper for use in Dramatiq background workers."""
        loop = asyncio.new_event_loop()
        try:
            return loop.run_until_complete(
                self._synthesizer.synthesize_episode(
                    script_content=script_content,
                    project_id=project_id,
                    podcast_id=podcast_id,
                    voice_overrides=voice_overrides,
                    background_music_path=background_music_path,
                )
            )
        finally:
            loop.close()
