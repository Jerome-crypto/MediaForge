"""Sprint 8.5: media intelligence layer tables."""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "009_media_intelligence"
down_revision: Union[str, None] = "008_story_video_studio"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "media_intelligence_records",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("asset_id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("duration_seconds", sa.Float(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("progress_percent", sa.Integer(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["asset_id"], ["assets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("asset_id"),
    )
    op.create_index("ix_media_intelligence_records_asset_id", "media_intelligence_records", ["asset_id"])
    op.create_index("ix_media_intelligence_records_project_id", "media_intelligence_records", ["project_id"])
    op.create_index("ix_media_intelligence_records_status", "media_intelligence_records", ["status"])

    op.create_table(
        "media_scenes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("media_record_id", sa.Uuid(), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("start_seconds", sa.Float(), nullable=False),
        sa.Column("end_seconds", sa.Float(), nullable=False),
        sa.Column("duration_seconds", sa.Float(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("visual_description", sa.Text(), nullable=True),
        sa.Column("face_count", sa.Integer(), nullable=True),
        sa.Column("emotion_label", sa.String(length=32), nullable=True),
        sa.Column("emotion_confidence", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["media_record_id"], ["media_intelligence_records.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_media_scenes_media_record_id", "media_scenes", ["media_record_id"])

    op.create_table(
        "media_shots",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("media_record_id", sa.Uuid(), nullable=False),
        sa.Column("scene_id", sa.Uuid(), nullable=True),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("start_seconds", sa.Float(), nullable=False),
        sa.Column("end_seconds", sa.Float(), nullable=False),
        sa.Column("duration_seconds", sa.Float(), nullable=False),
        sa.Column("transition_type", sa.String(length=32), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["media_record_id"], ["media_intelligence_records.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["scene_id"], ["media_scenes.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_media_shots_media_record_id", "media_shots", ["media_record_id"])
    op.create_index("ix_media_shots_scene_id", "media_shots", ["scene_id"])

    op.create_table(
        "media_frames",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("media_record_id", sa.Uuid(), nullable=False),
        sa.Column("scene_id", sa.Uuid(), nullable=True),
        sa.Column("timestamp_seconds", sa.Float(), nullable=False),
        sa.Column("storage_path", sa.String(length=1024), nullable=False),
        sa.Column("width", sa.Integer(), nullable=True),
        sa.Column("height", sa.Integer(), nullable=True),
        sa.Column("metadata_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["media_record_id"], ["media_intelligence_records.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["scene_id"], ["media_scenes.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_media_frames_media_record_id", "media_frames", ["media_record_id"])
    op.create_index("ix_media_frames_scene_id", "media_frames", ["scene_id"])

    op.create_table(
        "media_entities",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("media_record_id", sa.Uuid(), nullable=False),
        sa.Column("entity_type", sa.String(length=64), nullable=False),
        sa.Column("label", sa.String(length=255), nullable=False),
        sa.Column("timestamp_seconds", sa.Float(), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["media_record_id"], ["media_intelligence_records.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_media_entities_media_record_id", "media_entities", ["media_record_id"])
    op.create_index("ix_media_entities_entity_type", "media_entities", ["entity_type"])

    op.create_table(
        "media_activities",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("media_record_id", sa.Uuid(), nullable=False),
        sa.Column("activity_type", sa.String(length=64), nullable=False),
        sa.Column("start_seconds", sa.Float(), nullable=False),
        sa.Column("end_seconds", sa.Float(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["media_record_id"], ["media_intelligence_records.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_media_activities_media_record_id", "media_activities", ["media_record_id"])
    op.create_index("ix_media_activities_activity_type", "media_activities", ["activity_type"])

    op.create_table(
        "media_highlights",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("media_record_id", sa.Uuid(), nullable=False),
        sa.Column("start_seconds", sa.Float(), nullable=False),
        sa.Column("end_seconds", sa.Float(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["media_record_id"], ["media_intelligence_records.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_media_highlights_media_record_id", "media_highlights", ["media_record_id"])

    op.create_table(
        "media_ocr",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("media_record_id", sa.Uuid(), nullable=False),
        sa.Column("detected_text", sa.Text(), nullable=False),
        sa.Column("timestamp_seconds", sa.Float(), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["media_record_id"], ["media_intelligence_records.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_media_ocr_media_record_id", "media_ocr", ["media_record_id"])

    op.create_table(
        "media_speakers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("media_record_id", sa.Uuid(), nullable=False),
        sa.Column("speaker_label", sa.String(length=64), nullable=False),
        sa.Column("start_seconds", sa.Float(), nullable=False),
        sa.Column("end_seconds", sa.Float(), nullable=False),
        sa.Column("segment_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["media_record_id"], ["media_intelligence_records.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_media_speakers_media_record_id", "media_speakers", ["media_record_id"])

    op.create_table(
        "media_timeline",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("media_record_id", sa.Uuid(), nullable=False),
        sa.Column("timestamp_seconds", sa.Float(), nullable=False),
        sa.Column("entry_type", sa.String(length=32), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=True),
        sa.Column("content", sa.Text(), nullable=True),
        sa.Column("metadata_json", sa.Text(), nullable=True),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["media_record_id"], ["media_intelligence_records.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_media_timeline_media_record_id", "media_timeline", ["media_record_id"])
    op.create_index("ix_media_timeline_timestamp_seconds", "media_timeline", ["timestamp_seconds"])
    op.create_index("ix_media_timeline_entry_type", "media_timeline", ["entry_type"])

    op.create_table(
        "media_intelligence_jobs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("media_record_id", sa.Uuid(), nullable=False),
        sa.Column("job_type", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("progress_percent", sa.Integer(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["media_record_id"], ["media_intelligence_records.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_media_intelligence_jobs_media_record_id", "media_intelligence_jobs", ["media_record_id"])
    op.create_index("ix_media_intelligence_jobs_job_type", "media_intelligence_jobs", ["job_type"])
    op.create_index("ix_media_intelligence_jobs_status", "media_intelligence_jobs", ["status"])


def downgrade() -> None:
    op.drop_table("media_intelligence_jobs")
    op.drop_table("media_timeline")
    op.drop_table("media_speakers")
    op.drop_table("media_ocr")
    op.drop_table("media_highlights")
    op.drop_table("media_activities")
    op.drop_table("media_entities")
    op.drop_table("media_frames")
    op.drop_table("media_shots")
    op.drop_table("media_scenes")
    op.drop_table("media_intelligence_records")
