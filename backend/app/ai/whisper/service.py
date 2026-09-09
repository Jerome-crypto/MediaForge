"""Speech-to-text service supporting both Cloud Open-Source Whisper API (Groq) and local faster-whisper."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger

log = get_logger("mediaforge.ai.whisper")


from dataclasses import asdict, dataclass, field


@dataclass(slots=True)
class WhisperSegment:
    start: float
    end: float
    text: str
    confidence: float
    words: list[dict] = field(default_factory=list)


@dataclass(slots=True)
class TranscriptionResult:
    text: str
    language: str
    duration: float
    confidence_score: float
    segments: list[WhisperSegment]

    def to_json(self) -> str:
        return json.dumps(
            {
                "text": self.text,
                "language": self.language,
                "duration": self.duration,
                "confidence_score": self.confidence_score,
                "segments": [asdict(s) for s in self.segments],
            },
            ensure_ascii=False,
        )


@lru_cache(maxsize=1)
def _load_local_model():
    from faster_whisper import WhisperModel

    settings = get_settings()
    return WhisperModel(
        settings.whisper_model,
        device=settings.whisper_device,
        compute_type=settings.whisper_compute_type,
    )


class WhisperService:
    """Transcription service (Groq Cloud Whisper API or local faster-whisper)."""

    def transcribe(self, audio_path: Path) -> TranscriptionResult:
        if not audio_path.exists():
            raise FileNotFoundError(f"audio file not found: {audio_path}")

        settings = get_settings()
        
        if settings.whisper_provider == "groq":
            api_key = settings.groq_api_key or settings.llm_api_key
            if api_key:
                try:
                    return self._transcribe_groq(audio_path, api_key)
                except Exception as exc:
                    log.warning("whisper.groq_failed_fallback_local", error=str(exc))
            else:
                log.info("whisper.no_groq_key_using_local")

        return self._transcribe_local(audio_path)

    def _transcribe_groq(self, audio_path: Path, api_key: str) -> TranscriptionResult:
        """Remote transcription via Groq Cloud Whisper API (whisper-large-v3)."""
        url = "https://api.groq.com/openai/v1/audio/transcriptions"
        headers = {"Authorization": f"Bearer {api_key}"}

        with open(audio_path, "rb") as audio_file:
            files = {"file": (audio_path.name, audio_file)}
            data = {
                "model": "whisper-large-v3",
                "response_format": "verbose_json",
            }
            with httpx.Client(timeout=180.0) as client:
                response = client.post(url, headers=headers, files=files, data=data)
                response.raise_for_status()
                payload = response.json()

        full_text = payload.get("text", "").strip()
        language = payload.get("language", "unknown")
        duration = float(payload.get("duration", 0.0))

        raw_segments = payload.get("segments", [])
        segments: list[WhisperSegment] = []
        confidences: list[float] = []

        for seg in raw_segments:
            conf = float(seg.get("confidence", 0.95))
            confidences.append(conf)
            seg_words = [
                {
                    "word": str(w.get("word", "")).strip(),
                    "start": round(float(w.get("start", 0.0)), 2),
                    "end": round(float(w.get("end", 0.0)), 2),
                }
                for w in seg.get("words", [])
            ]
            segments.append(
                WhisperSegment(
                    start=round(float(seg.get("start", 0.0)), 2),
                    end=round(float(seg.get("end", 0.0)), 2),
                    text=str(seg.get("text", "")).strip(),
                    confidence=round(conf, 4),
                    words=seg_words,
                )
            )

        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.95

        log.info("whisper.groq.success", duration=duration, language=language)

        return TranscriptionResult(
            text=full_text,
            language=language,
            duration=round(duration, 2),
            confidence_score=round(avg_confidence, 4),
            segments=segments,
        )

    def _transcribe_local(self, audio_path: Path) -> TranscriptionResult:
        """Local speech-to-text via faster-whisper with word timestamps."""
        model = _load_local_model()
        segments_iter, info = model.transcribe(
            str(audio_path),
            beam_size=5,
            vad_filter=True,
            word_timestamps=True,
        )

        segments: list[WhisperSegment] = []
        texts: list[str] = []
        confidences: list[float] = []

        for segment in segments_iter:
            confidence = max(0.0, min(1.0, 1.0 + segment.avg_logprob))
            seg_words = []
            if getattr(segment, "words", None):
                for w in segment.words:
                    seg_words.append({
                        "word": str(w.word).strip(),
                        "start": round(float(w.start), 2),
                        "end": round(float(w.end), 2),
                    })
            segments.append(
                WhisperSegment(
                    start=round(float(segment.start), 2),
                    end=round(float(segment.end), 2),
                    text=segment.text.strip(),
                    confidence=round(confidence, 4),
                    words=seg_words,
                )
            )
            texts.append(segment.text.strip())
            confidences.append(confidence)

        full_text = " ".join(t for t in texts if t)
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0
        duration = info.duration if info.duration else (segments[-1].end if segments else 0.0)

        return TranscriptionResult(
            text=full_text,
            language=info.language or "unknown",
            duration=round(duration, 2),
            confidence_score=round(avg_confidence, 4),
            segments=segments,
        )
