"""Content studio domain types."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class VersionResult:
    version: str
    title: str | None
    content: str
    metadata: dict[str, object] = field(default_factory=dict)


@dataclass(slots=True)
class GenerationResult:
    content_type: str
    tone: str
    versions: list[VersionResult] = field(default_factory=list)
