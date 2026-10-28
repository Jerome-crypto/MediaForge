"""Automated Short-Form Clip Generator for TikTok, Reels, and YouTube Shorts (9:16)."""
from __future__ import annotations

import json
import re
import subprocess
import tempfile
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.ai.video_edit.editor import AIVideoEditor
from app.core.config import ensure_ffmpeg_in_path
from app.core.errors import NotFoundError, ValidationError
from app.core.logging import get_logger
from app.db.sync_session import sync_session_scope
from app.models.asset import Asset, AssetType
from app.models.transcript import Transcript
from app.storage.minio import (
    TRANSCRIPTS_BUCKET,
    UPLOADS_BUCKET,
    download_file,
    get_object,
    signed_url,
    upload_file,
)

log = get_logger("mediaforge.services.clip_generator")

HOOK_KEYWORDS = {
    "why", "how", "secret", "never", "always", "important", "remember",
    "imagine", "impact", "transform", "change", "success", "future",
    "key", "crucial", "powerful", "biggest", "mistake", "lesson",
    "watch", "look", "listen", "truth", "problem", "solution",
}


@dataclass(slots=True)
class ClipCandidate:
    start_seconds: float
    end_seconds: float
    title: str
    reason: str
    score: float


class ClipGeneratorService:
    """Detects high-engagement segments and creates 9:16 vertical clips with karaoke captions."""

    def __init__(self, editor: AIVideoEditor | None = None) -> None:
        self._editor = editor or AIVideoEditor()

    def generate_clips_sync(
        self,
        *,
        project_id: uuid.UUID,
        asset_id: uuid.UUID | None = None,
        preset: str = "social_reel",
        max_clips: int = 3,
        min_duration_s: float = 20.0,
        max_duration_s: float = 55.0,
    ) -> list[dict[str, Any]]:
        """Synchronous clip generation executed in worker or async thread."""
        ensure_ffmpeg_in_path()

        with sync_session_scope() as session:
            # 1. Resolve source video asset
            from sqlalchemy import select as sa_select

            target_asset: Asset | None = None
            if asset_id:
                target_asset = session.execute(
                    sa_select(Asset).where(Asset.id == asset_id)
                ).scalar_one_or_none()
            else:
                # Find first video asset in project
                video_assets = session.execute(
                    sa_select(Asset).where(
                        Asset.project_id == project_id,
                        Asset.file_type == AssetType.VIDEO.value,
                    )
                ).scalars().all()
                if video_assets:
                    target_asset = video_assets[0]

            if not target_asset:
                raise NotFoundError(f"No video asset found in project {project_id}")

            source_asset_id = target_asset.id
            storage_key = target_asset.storage_path
            original_filename = target_asset.original_filename or target_asset.file_name

            # 2. Look up transcript and whisper word segments
            whisper_segments: list[dict[str, Any]] = []
            transcript = session.execute(
                sa_select(Transcript).where(Transcript.asset_id == source_asset_id)
            ).scalars().first()

            if transcript and transcript.json_storage_path:
                try:
                    raw_json = get_object(TRANSCRIPTS_BUCKET, transcript.json_storage_path)
                    data = json.loads(raw_json.decode("utf-8"))
                    whisper_segments = data.get("segments") or []
                except Exception as exc:
                    log.warning("clip_generator.fetch_transcript_failed", error=str(exc))

        # 3. Work inside temporary directory
        with tempfile.TemporaryDirectory(prefix="mf-clips-") as tmp:
            work = Path(tmp)
            suffix = Path(original_filename).suffix or ".mp4"
            src_video = work / f"source{suffix}"

            log.info("clip_generator.downloading_source", asset_id=str(source_asset_id))
            download_file(UPLOADS_BUCKET, storage_key, src_video)

            # Measure source video duration
            video_duration = self._get_duration(src_video)
            if video_duration <= 5.0:
                raise ValidationError("Video duration is too short for clip generation (<5s)")

            # If no transcription pre-cached, transcribe audio on the fly
            if not whisper_segments and self._has_audio(src_video):
                whisper_segments = self._transcribe_on_the_fly(src_video, work)

            # 4. Detect highlight moments / candidate windows
            candidates = self.find_clip_candidates(
                whisper_segments=whisper_segments,
                total_duration=video_duration,
                max_clips=max_clips,
                min_duration_s=min_duration_s,
                max_duration_s=max_duration_s,
            )

            log.info(
                "clip_generator.candidates_selected",
                count=len(candidates),
                asset_id=str(source_asset_id),
            )

            created_clips: list[dict[str, Any]] = []

            # 5. Render each candidate clip
            for idx, candidate in enumerate(candidates, start=1):
                clip_start = candidate.start_seconds
                clip_end = min(candidate.end_seconds, video_duration)
                clip_dur = clip_end - clip_start

                if clip_dur < 5.0:
                    continue

                log.info(
                    "clip_generator.rendering_clip",
                    index=idx,
                    title=candidate.title,
                    start=clip_start,
                    end=clip_end,
                )

                # Trim segment from source
                trimmed_raw = work / f"trimmed_{idx}{suffix}"
                self._trim_segment(src_video, trimmed_raw, clip_start, clip_dur)

                # Extract and shift whisper segments for this time window
                shifted_segments = self._shift_whisper_segments(
                    whisper_segments, clip_start, clip_end
                )

                # Edit trimmed chunk with preset (9:16 smart crop + karaoke captions + EBU R128)
                out_clip = work / f"clip_{idx}_vertical{suffix}"
                edit_result = self._editor.edit(
                    source=trimmed_raw,
                    preset_name=preset,
                    whisper_segments=shifted_segments if shifted_segments else None,
                    target_aspect_ratio="9:16",
                    output_path=out_clip,
                )

                if not out_clip.exists() or out_clip.stat().st_size == 0:
                    log.warning("clip_generator.render_failed_for_segment", index=idx)
                    continue

                # 6. Store in MinIO and database
                clip_id = uuid.uuid4()
                clean_title = re.sub(r"[^\w\s-]", "", candidate.title).strip().replace(" ", "_")
                clip_filename = f"clip_{idx}_{clean_title}_9x16{suffix}"
                storage_path = f"{project_id}/{clip_id}/{clip_filename}"

                upload_file(out_clip, UPLOADS_BUCKET, storage_path, "video/mp4")
                file_size = out_clip.stat().st_size

                with sync_session_scope() as session:
                    new_asset = Asset(
                        id=clip_id,
                        project_id=project_id,
                        file_name=clip_filename,
                        original_filename=f"{candidate.title} (Short Clip)",
                        file_type=AssetType.VIDEO.value,
                        mime_type="video/mp4",
                        storage_path=storage_path,
                        size=file_size,
                        processing_status="completed",
                    )
                    session.add(new_asset)
                    session.commit()

                url = signed_url(UPLOADS_BUCKET, storage_path)
                created_clips.append(
                    {
                        "asset_id": str(clip_id),
                        "file_name": clip_filename,
                        "title": candidate.title,
                        "reason": candidate.reason,
                        "start_seconds": clip_start,
                        "end_seconds": clip_end,
                        "duration_seconds": edit_result.duration_seconds or clip_dur,
                        "download_url": url,
                        "file_size": file_size,
                        "aspect_ratio": "9:16",
                        "captions_burned": edit_result.captions_generated,
                    }
                )

            return created_clips

    # ── Highlight Detection Algorithm ──────────────────────────────────────────

    def find_clip_candidates(
        self,
        whisper_segments: list[dict[str, Any]],
        total_duration: float,
        max_clips: int = 3,
        min_duration_s: float = 20.0,
        max_duration_s: float = 55.0,
    ) -> list[ClipCandidate]:
        """Identifies optimal time windows for high-impact vertical short clips."""
        if total_duration <= max_duration_s:
            # Video is already short — convert whole video into 1 clip
            return [
                ClipCandidate(
                    start_seconds=0.0,
                    end_seconds=total_duration,
                    title="Feature Highlight",
                    reason="Complete focused video segment",
                    score=1.0,
                )
            ]

        # Scenario A: We have transcript segments with timestamps
        if whisper_segments:
            candidates: list[ClipCandidate] = []
            n_segs = len(whisper_segments)

            for i in range(n_segs):
                start_time = whisper_segments[i].get("start", 0.0)
                if start_time + min_duration_s > total_duration:
                    break

                # Accumulate segments until duration is within [min_duration_s, max_duration_s]
                curr_text_parts: list[str] = []
                best_end = start_time + min_duration_s
                best_text = ""

                for j in range(i, n_segs):
                    seg = whisper_segments[j]
                    seg_text = seg.get("text", "").strip()
                    curr_text_parts.append(seg_text)
                    seg_end = seg.get("end", seg.get("start", 0.0) + 2.0)
                    window_dur = seg_end - start_time

                    if window_dur >= min_duration_s:
                        # Prefer ending on full sentences (period, question, exclamation)
                        if seg_text.endswith((".", "!", "?")) or window_dur >= max_duration_s - 5.0:
                            best_end = min(seg_end, start_time + max_duration_s)
                            best_text = " ".join(curr_text_parts)
                            break
                        best_end = seg_end
                        best_text = " ".join(curr_text_parts)

                    if window_dur >= max_duration_s:
                        best_end = start_time + max_duration_s
                        best_text = " ".join(curr_text_parts)
                        break

                if not best_text:
                    continue

                # Score the candidate window
                words = re.findall(r"\w+", best_text.lower())
                if not words:
                    continue

                score = 0.0
                # 1. Hook score in opening words
                opening_words = set(words[:15])
                hook_hits = opening_words.intersection(HOOK_KEYWORDS)
                score += min(len(hook_hits) * 0.25, 0.75)

                # 2. Key impact keywords throughout segment
                all_hits = set(words).intersection(HOOK_KEYWORDS)
                score += min(len(all_hits) * 0.1, 0.8)

                # 3. Speech pacing / word density (words per second)
                dur = best_end - start_time
                wps = len(words) / max(dur, 1.0)
                if 2.0 <= wps <= 4.0:  # natural conversational/engaging speech rate
                    score += 0.5

                # Generate a concise title from the first sentence
                first_sentence = re.split(r"[.!?]", best_text)[0].strip()
                title = first_sentence[:45] if first_sentence else f"Highlight {i + 1}"
                if len(title) < 10:
                    title = f"Moment at {int(start_time)}s"

                candidates.append(
                    ClipCandidate(
                        start_seconds=start_time,
                        end_seconds=best_end,
                        title=title.title(),
                        reason="High engagement speech & natural thought boundary",
                        score=score,
                    )
                )

            # Sort by score descending and select non-overlapping candidates
            candidates.sort(key=lambda c: c.score, reverse=True)
            selected: list[ClipCandidate] = []

            for cand in candidates:
                # Check for significant overlap (>10s overlap with already chosen)
                overlaps = any(
                    not (cand.end_seconds <= s.start_seconds + 5 or cand.start_seconds >= s.end_seconds - 5)
                    for s in selected
                )
                if not overlaps:
                    selected.append(cand)
                    if len(selected) >= max_clips:
                        break

            if selected:
                # Sort selected chronologically for a natural viewing sequence
                selected.sort(key=lambda c: c.start_seconds)
                return selected

        # Scenario B: Fallback heuristic splitting when no speech transcript
        clip_len = min(40.0, total_duration / max_clips)
        step = (total_duration - clip_len) / max(max_clips, 1)
        fallback_clips: list[ClipCandidate] = []

        for k in range(max_clips):
            st = k * step
            en = min(st + clip_len, total_duration)
            fallback_clips.append(
                ClipCandidate(
                    start_seconds=st,
                    end_seconds=en,
                    title=f"Viral Clip Part {k + 1}",
                    reason="Visual highlight segment",
                    score=0.5,
                )
            )

        return fallback_clips

    # ── Helpers ────────────────────────────────────────────────────────────────

    @staticmethod
    def _get_duration(path: Path) -> float:
        cmd = [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(path),
        ]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=10)
            return float(res.stdout.strip())
        except Exception:
            return 30.0

    @staticmethod
    def _has_audio(path: Path) -> bool:
        cmd = [
            "ffprobe", "-v", "error",
            "-select_streams", "a:0",
            "-show_entries", "stream=codec_type",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(path),
        ]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            return bool(res.stdout.strip())
        except Exception:
            return False

    @staticmethod
    def _transcribe_on_the_fly(video_path: Path, work_dir: Path) -> list[dict[str, Any]]:
        """Extracts mono 16kHz audio and transcribes via WhisperService."""
        audio_wav = work_dir / "temp_audio_for_clips.wav"
        try:
            subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-i", str(video_path),
                    "-vn", "-acodec", "pcm_s16le",
                    "-ar", "16000", "-ac", "1",
                    str(audio_wav),
                ],
                check=True,
                capture_output=True,
                timeout=120,
            )
            if audio_wav.exists() and audio_wav.stat().st_size > 1000:
                from app.ai.whisper.service import WhisperService
                res = WhisperService().transcribe(audio_wav)
                return [
                    {
                        "start": s.start,
                        "end": s.end,
                        "text": s.text,
                        "words": getattr(s, "words", None) or [],
                    }
                    for s in res.segments
                ]
        except Exception as exc:
            log.warning("clip_generator.on_the_fly_transcription_error", error=str(exc))
        return []

    @staticmethod
    def _trim_segment(src: Path, dst: Path, start_s: float, dur_s: float) -> None:
        """Trims segment with FFmpeg, re-encoding cleanly."""
        cmd = [
            "ffmpeg", "-y",
            "-ss", f"{start_s:.2f}",
            "-i", str(src),
            "-t", f"{dur_s:.2f}",
            "-c:v", "libx264",
            "-preset", "fast",
            "-c:a", "aac",
            "-b:a", "192k",
            "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
            str(dst),
        ]
        subprocess.run(cmd, check=True, capture_output=True, timeout=300)

    @staticmethod
    def _shift_whisper_segments(
        segments: list[dict[str, Any]], start_s: float, end_s: float
    ) -> list[dict[str, Any]]:
        """Filters segments to [start_s, end_s] and shifts timestamps by -start_s."""
        shifted: list[dict[str, Any]] = []
        for s in segments:
            seg_start = s.get("start", 0.0)
            seg_end = s.get("end", seg_start)

            # Skip segments completely outside target window
            if seg_end < start_s or seg_start > end_s:
                continue

            # Shift segment
            new_s = {
                "start": max(0.0, seg_start - start_s),
                "end": max(0.0, seg_end - start_s),
                "text": s.get("text", ""),
                "words": [],
            }

            raw_words = s.get("words") or []
            shifted_words = []
            for w in raw_words:
                w_start = w.get("start", 0.0)
                w_end = w.get("end", w_start)
                if start_s <= w_start <= end_s or start_s <= w_end <= end_s:
                    shifted_words.append(
                        {
                            "word": w.get("word", ""),
                            "start": max(0.0, w_start - start_s),
                            "end": max(0.0, w_end - start_s),
                        }
                    )
            new_s["words"] = shifted_words
            shifted.append(new_s)
        return shifted
