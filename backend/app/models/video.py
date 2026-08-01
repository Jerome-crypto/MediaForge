"""Story video studio ORM models."""
from __future__ import annotations

import enum
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Float, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPKMixin

if TYPE_CHECKING:
    from app.models.asset import Asset
    from app.models.project import Project
    from app.models.story import Story
    from app.models.voice import Narration

class VideoTemplateType(str, enum.Enum):
    NGO_IMPACT_STORY = "ngo_impact_story"
    COMMUNITY_STORY = "community_story"
    SCHOOL_EVENT = "school_event"
    CHURCH_STORY = "church_story"
    BUSINESS_STORY = "business_story"
    PROJECT_SHOWCASE = "project_showcase"
    SUCCESS_STORY = "success_story"


class VideoAspectRatio(str, enum.Enum):
    LANDSCAPE_16_9 = "16_9"
    PORTRAIT_9_16 = "9_16"
    SQUARE_1_1 = "1_1"


class VideoResolution(str, enum.Enum):
    HD_720P = "720p"
    FULL_HD_1080P = "1080p"


class VideoProjectStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class VideoJobType(str, enum.Enum):
    SCENE_GENERATION = "scene_generation"
    ASSET_MATCHING = "asset_matching"
    SUBTITLE_GENERATION = "subtitle_generation"
    VIDEO_RENDER = "video_render"
    PREVIEW_RENDER = "preview_render"
    STORY_VIDEO_GENERATION = "story_video_generation"


class VideoRenderType(str, enum.Enum):
    PREVIEW = "preview"
    FINAL = "final"


class SubtitleFormat(str, enum.Enum):
    SRT = "srt"
    VTT = "vtt"


class SceneType(str, enum.Enum):
    INTRO = "intro"
    STORY_SECTION = "story_section"
    IMAGE_SLIDESHOW = "image_slideshow"
    VIDEO_CLIP = "video_clip"
    TITLE_CARD = "title_card"
    OUTRO = "outro"


class VideoTemplate(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "video_templates"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    template_type: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    layout_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(nullable=False, default=True)


class VideoProject(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "video_projects"

    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    story_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("stories.id", ondelete="CASCADE"), index=True
    )
    narration_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("narrations.id", ondelete="SET NULL"), nullable=True, index=True
    )
    template_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    aspect_ratios_json: Mapped[str] = mapped_column(Text, nullable=False)
    resolution: Mapped[str] = mapped_column(String(16), nullable=False, default=VideoResolution.FULL_HD_1080P.value)
    brand_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    video_plan_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=VideoProjectStatus.PENDING.value, index=True
    )
    progress_percent: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped[Project] = relationship("Project", back_populates="video_projects")
    story: Mapped[Story] = relationship("Story", back_populates="video_projects")
    narration: Mapped[Narration | None] = relationship("Narration", back_populates="video_projects")
    scenes: Mapped[list[VideoScene]] = relationship(
        "VideoScene", back_populates="video_project", cascade="all, delete-orphan"
    )
    renders: Mapped[list[VideoRender]] = relationship(
        "VideoRender", back_populates="video_project", cascade="all, delete-orphan"
    )
    subtitles: Mapped[list[SubtitleFile]] = relationship(
        "SubtitleFile", back_populates="video_project", cascade="all, delete-orphan"
    )
    jobs: Mapped[list[VideoJob]] = relationship(
        "VideoJob", back_populates="video_project", cascade="all, delete-orphan"
    )
    scores: Mapped[list[VideoScore]] = relationship(
        "VideoScore", back_populates="video_project", cascade="all, delete-orphan"
    )


class VideoScene(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "video_scenes"

    video_project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("video_projects.id", ondelete="CASCADE"), index=True
    )
    rank: Mapped[int] = mapped_column(Integer, nullable=False, default=0, index=True)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    narrative_section: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    scene_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    duration_seconds: Mapped[float] = mapped_column(Float, nullable=False, default=5.0)
    start_offset_seconds: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    text_overlay_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    primary_asset_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("assets.id", ondelete="SET NULL"), nullable=True, index=True
    )

    video_project: Mapped[VideoProject] = relationship("VideoProject", back_populates="scenes")
    primary_asset: Mapped[Asset | None] = relationship("Asset")
    matched_assets: Mapped[list[VideoSceneAsset]] = relationship(
        "VideoSceneAsset", back_populates="scene", cascade="all, delete-orphan"
    )


class VideoSceneAsset(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "video_assets"

    video_scene_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("video_scenes.id", ondelete="CASCADE"), index=True
    )
    asset_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("assets.id", ondelete="CASCADE"), index=True
    )
    match_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    match_reason: Mapped[str | None] = mapped_column(String(512), nullable=True)

    scene: Mapped[VideoScene] = relationship("VideoScene", back_populates="matched_assets")
    asset: Mapped[Asset] = relationship("Asset")


class VideoRender(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "video_renders"

    video_project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("video_projects.id", ondelete="CASCADE"), index=True
    )
    render_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    aspect_ratio: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    resolution: Mapped[str] = mapped_column(String(16), nullable=False)
    format: Mapped[str] = mapped_column(String(16), nullable=False, default="mp4")
    storage_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    content_type: Mapped[str] = mapped_column(String(128), nullable=False, default="video/mp4")
    width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)

    video_project: Mapped[VideoProject] = relationship("VideoProject", back_populates="renders")


class SubtitleFile(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "subtitle_files"

    video_project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("video_projects.id", ondelete="CASCADE"), index=True
    )
    format: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    language: Mapped[str] = mapped_column(String(16), nullable=False, default="en")
    storage_path: Mapped[str] = mapped_column(String(1024), nullable=False)

    video_project: Mapped[VideoProject] = relationship("VideoProject", back_populates="subtitles")


class VideoJob(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "video_jobs"

    video_project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("video_projects.id", ondelete="CASCADE"), index=True
    )
    job_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default=VideoProjectStatus.PENDING.value, index=True
    )
    progress_percent: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    video_project: Mapped[VideoProject] = relationship("VideoProject", back_populates="jobs")


class VideoScore(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "video_scores"

    video_project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("video_projects.id", ondelete="CASCADE"), index=True
    )
    scene_coverage: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    narration_alignment: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    text_visibility: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    asset_utilization: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    story_flow: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    overall_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0, index=True)
    analysis_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    video_project: Mapped[VideoProject] = relationship("VideoProject", back_populates="scores")
