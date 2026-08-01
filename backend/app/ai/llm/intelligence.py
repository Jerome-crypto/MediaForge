"""Content intelligence analysis — legacy wrapper over knowledge layer."""
from __future__ import annotations

from typing import Protocol

from app.ai.knowledge.service import KnowledgeGenerationService
from app.ai.llm.provider import IntelligenceAnalysis, get_llm_provider


class _LegacyLLM(Protocol):
    def analyze_transcript(self, transcript: str, *, language: str | None = None) -> IntelligenceAnalysis: ...


class ContentIntelligenceEngine:
    """Generate structured metadata from transcript text."""

    WORDS_PER_MINUTE = 200

    def __init__(self, llm: _LegacyLLM | None = None) -> None:
        self._llm = llm or get_llm_provider()

    def analyze(self, transcript: str, *, language: str | None = None) -> IntelligenceAnalysis:
        if not transcript.strip():
            raise ValueError("transcript is empty")
        return self._llm.analyze_transcript(transcript, language=language)

    @staticmethod
    def estimate_read_time(word_count: int) -> int:
        """Return estimated read time in minutes."""
        return max(1, round(word_count / ContentIntelligenceEngine.WORDS_PER_MINUTE))
