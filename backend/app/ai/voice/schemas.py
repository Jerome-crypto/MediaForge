"""Voice / narration AI schemas."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class AudioFile:
    data: bytes
    format: str
    duration_seconds: float
    content_type: str


@dataclass(slots=True)
class StoredAudioAsset:
    format: str
    storage_path: str
    duration_seconds: float
    file_size: int
    content_type: str
    download_url: str | None = None


@dataclass(slots=True)
class NarrationGenerationResult:
    source_text: str
    assets: list[StoredAudioAsset] = field(default_factory=list)
