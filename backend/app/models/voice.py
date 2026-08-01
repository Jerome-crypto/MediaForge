"""Voice studio ORM models."""
from __future__ import annotations

import enum
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Float, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPKMixin

if TYPE_CHECKING:
    from app.models.generated_content import GeneratedContent
    from app.models.podcast import Podcast
    from app.models.project import Project
    from app.models.story import Story
    from app.models.video import VideoProject


class VoiceEngine(str, enum.Enum):
    KOKORO = "kokoro"
    PIPER = "piper"
    XTTS = "xtts"


class VoiceStatus(str, enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class VoiceProfile(str, enum.Enum):
    PROFESSIONAL_NARRATOR = "professional_narrator"
    WARM_STORYTELLER = "warm_storyteller"
    COMMUNITY_LEADER = "community_leader"
    NEWS_REPORTER = "news_reporter"
    EDUCATOR = "educator"
    DOCUMENTARY_NARRATOR = "documentary_narrator"
    MOTIVATIONAL_SPEAKER = "motivational_speaker"


class NarrationStyle(str, enum.Enum):
    NORMAL = "normal"
    FORMAL = "formal"
    INSPIRATIONAL = "inspirational"
    CONVERSATIONAL = "conversational"
    DOCUMENTARY = "documentary"
    EDUCATIONAL = "educational"


class NarrationSourceType(str, enum.Enum):
    STORY = "story"
    PODCAST_SCRIPT = "podcast_script"
    BLOG_ARTICLE = "blog_article"
    IMPACT_STORY = "impact_story"
    CUSTOM_TEXT = "custom_text"


class NarrationStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class NarrationJobType(str, enum.Enum):
    NARRATION_GENERATION = "narration_generation"
    VOICE_PREVIEW = "voice_preview"
    PODCAST_NARRATION = "podcast_narration"
    STORY_NARRATION = "story_narration"


class AudioFormat(str, enum.Enum):
    MP3 = "mp3"
    WAV = "wav"
    PREVIEW = "preview"


class Voice(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "voices"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    language: Mapped[str] = mapped_column(String(16), nullable=False, default="en", index=True)
    gender: Mapped[str | None] = mapped_column(String(32), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    engine: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    engine_voice_id: Mapped[str] = mapped_column(String(128), nullable=False)
    profile_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    sample_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=VoiceStatus.ACTIVE.value, index=True
    )

    narrations: Mapped[list[Narration]] = relationship("Narration", back_populates="voice")


class Narration(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "narrations"

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    voice_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("voices.id", ondelete="RESTRICT"), index=True
    )
    source_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    narration_style: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    source_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    story_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("stories.id", ondelete="SET NULL"), nullable=True, index=True
    )
    podcast_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("podcasts.id", ondelete="SET NULL"), nullable=True, index=True
    )
    generated_content_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("generated_content.id", ondelete="SET NULL"), nullable=True, index=True
    )
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=NarrationStatus.PENDING.value, index=True
    )
    progress_percent: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped[Project] = relationship("Project", back_populates="narrations")
    voice: Mapped[Voice] = relationship("Voice", back_populates="narrations")
    story: Mapped[Story | None] = relationship("Story", back_populates="narrations")
    podcast: Mapped[Podcast | None] = relationship("Podcast", back_populates="narrations")
    generated_content: Mapped[GeneratedContent | None] = relationship(
        "GeneratedContent", back_populates="narrations"
    )
    audio_assets: Mapped[list[AudioAsset]] = relationship(
        "AudioAsset", back_populates="narration", cascade="all, delete-orphan"
    )
    jobs: Mapped[list[NarrationJob]] = relationship(
        "NarrationJob", back_populates="narration", cascade="all, delete-orphan"
    )
    video_projects: Mapped[list["VideoProject"]] = relationship("VideoProject", back_populates="narration")


class AudioAsset(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "audio_assets"

    narration_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("narrations.id", ondelete="CASCADE"), index=True
    )
    voice_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("voices.id", ondelete="RESTRICT"), index=True
    )
    format: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    storage_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    content_type: Mapped[str] = mapped_column(String(128), nullable=False)

    narration: Mapped[Narration] = relationship("Narration", back_populates="audio_assets")
    voice: Mapped[Voice] = relationship("Voice")


class NarrationJob(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "narration_jobs"

    narration_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("narrations.id", ondelete="CASCADE"), index=True
    )
    job_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=NarrationStatus.PENDING.value, index=True
    )
    progress_percent: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    narration: Mapped[Narration] = relationship("Narration", back_populates="jobs")
