"""Sprint 8: story video studio tables."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "008_story_video_studio"
down_revision: Union[str, None] = "007_voice_studio"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _template_seed_rows() -> list[dict]:
    templates = [
        ("NGO Impact Story", "ngo_impact_story", "Impact-focused NGO storytelling layout"),
        ("Community Story", "community_story", "Community-centered narrative layout"),
        ("School Event", "school_event", "School and education event layout"),
        ("Church Story", "church_story", "Faith-based community story layout"),
        ("Business Story", "business_story", "Professional business showcase layout"),
        ("Project Showcase", "project_showcase", "Project outcomes and milestones layout"),
        ("Success Story", "success_story", "Success and testimonial layout"),
    ]
    return [
        {
            "id": str(uuid.uuid4()),
            "name": name,
            "template_type": template_type,
            "description": description,
            "layout_json": None,
            "is_active": True,
        }
        for name, template_type, description in templates
    ]


def upgrade() -> None:
    op.create_table(
        "video_templates",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("template_type", sa.String(length=64), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("layout_json", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("template_type"),
    )
    op.create_index("ix_video_templates_template_type", "video_templates", ["template_type"])

    op.create_table(
        "video_projects",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("story_id", sa.Uuid(), nullable=False),
        sa.Column("narration_id", sa.Uuid(), nullable=True),
        sa.Column("template_type", sa.String(length=64), nullable=False),
        sa.Column("aspect_ratios_json", sa.Text(), nullable=False),
        sa.Column("resolution", sa.String(length=16), nullable=False),
        sa.Column("brand_json", sa.Text(), nullable=True),
        sa.Column("video_plan_json", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("progress_percent", sa.Integer(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["narration_id"], ["narrations.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["story_id"], ["stories.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_video_projects_project_id", "video_projects", ["project_id"])
    op.create_index("ix_video_projects_story_id", "video_projects", ["story_id"])
    op.create_index("ix_video_projects_narration_id", "video_projects", ["narration_id"])
    op.create_index("ix_video_projects_template_type", "video_projects", ["template_type"])
    op.create_index("ix_video_projects_status", "video_projects", ["status"])

    op.create_table(
        "video_scenes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("video_project_id", sa.Uuid(), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=512), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("narrative_section", sa.String(length=128), nullable=True),
        sa.Column("scene_type", sa.String(length=64), nullable=False),
        sa.Column("duration_seconds", sa.Float(), nullable=False),
        sa.Column("start_offset_seconds", sa.Float(), nullable=False),
        sa.Column("text_overlay_json", sa.Text(), nullable=True),
        sa.Column("primary_asset_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["primary_asset_id"], ["assets.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["video_project_id"], ["video_projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_video_scenes_video_project_id", "video_scenes", ["video_project_id"])
    op.create_index("ix_video_scenes_rank", "video_scenes", ["rank"])
    op.create_index("ix_video_scenes_narrative_section", "video_scenes", ["narrative_section"])
    op.create_index("ix_video_scenes_scene_type", "video_scenes", ["scene_type"])
    op.create_index("ix_video_scenes_primary_asset_id", "video_scenes", ["primary_asset_id"])

    op.create_table(
        "video_assets",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("video_scene_id", sa.Uuid(), nullable=False),
        sa.Column("asset_id", sa.Uuid(), nullable=False),
        sa.Column("match_score", sa.Float(), nullable=False),
        sa.Column("match_reason", sa.String(length=512), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["asset_id"], ["assets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["video_scene_id"], ["video_scenes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_video_assets_video_scene_id", "video_assets", ["video_scene_id"])
    op.create_index("ix_video_assets_asset_id", "video_assets", ["asset_id"])

    op.create_table(
        "video_renders",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("video_project_id", sa.Uuid(), nullable=False),
        sa.Column("render_type", sa.String(length=32), nullable=False),
        sa.Column("aspect_ratio", sa.String(length=16), nullable=False),
        sa.Column("resolution", sa.String(length=16), nullable=False),
        sa.Column("format", sa.String(length=16), nullable=False),
        sa.Column("storage_path", sa.String(length=1024), nullable=False),
        sa.Column("duration_seconds", sa.Float(), nullable=True),
        sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column("content_type", sa.String(length=128), nullable=False),
        sa.Column("width", sa.Integer(), nullable=True),
        sa.Column("height", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["video_project_id"], ["video_projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_video_renders_video_project_id", "video_renders", ["video_project_id"])
    op.create_index("ix_video_renders_render_type", "video_renders", ["render_type"])
    op.create_index("ix_video_renders_aspect_ratio", "video_renders", ["aspect_ratio"])

    op.create_table(
        "subtitle_files",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("video_project_id", sa.Uuid(), nullable=False),
        sa.Column("format", sa.String(length=16), nullable=False),
        sa.Column("language", sa.String(length=16), nullable=False),
        sa.Column("storage_path", sa.String(length=1024), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["video_project_id"], ["video_projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_subtitle_files_video_project_id", "subtitle_files", ["video_project_id"])
    op.create_index("ix_subtitle_files_format", "subtitle_files", ["format"])

    op.create_table(
        "video_jobs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("video_project_id", sa.Uuid(), nullable=False),
        sa.Column("job_type", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("progress_percent", sa.Integer(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["video_project_id"], ["video_projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_video_jobs_video_project_id", "video_jobs", ["video_project_id"])
    op.create_index("ix_video_jobs_job_type", "video_jobs", ["job_type"])
    op.create_index("ix_video_jobs_status", "video_jobs", ["status"])

    op.create_table(
        "video_scores",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("video_project_id", sa.Uuid(), nullable=False),
        sa.Column("scene_coverage", sa.Float(), nullable=False),
        sa.Column("narration_alignment", sa.Float(), nullable=False),
        sa.Column("text_visibility", sa.Float(), nullable=False),
        sa.Column("asset_utilization", sa.Float(), nullable=False),
        sa.Column("story_flow", sa.Float(), nullable=False),
        sa.Column("overall_score", sa.Float(), nullable=False),
        sa.Column("analysis_notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["video_project_id"], ["video_projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_video_scores_video_project_id", "video_scores", ["video_project_id"])
    op.create_index("ix_video_scores_overall_score", "video_scores", ["overall_score"])

    now = datetime.now(timezone.utc)
    templates = sa.table(
        "video_templates",
        sa.column("id", sa.Uuid()),
        sa.column("name", sa.String()),
        sa.column("template_type", sa.String()),
        sa.column("description", sa.Text()),
        sa.column("layout_json", sa.Text()),
        sa.column("is_active", sa.Boolean()),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    op.bulk_insert(
        templates,
        [{**row, "created_at": now, "updated_at": now} for row in _template_seed_rows()],
    )


def downgrade() -> None:
    op.drop_index("ix_video_scores_overall_score", table_name="video_scores")
    op.drop_index("ix_video_scores_video_project_id", table_name="video_scores")
    op.drop_table("video_scores")

    op.drop_index("ix_video_jobs_status", table_name="video_jobs")
    op.drop_index("ix_video_jobs_job_type", table_name="video_jobs")
    op.drop_index("ix_video_jobs_video_project_id", table_name="video_jobs")
    op.drop_table("video_jobs")

    op.drop_index("ix_subtitle_files_format", table_name="subtitle_files")
    op.drop_index("ix_subtitle_files_video_project_id", table_name="subtitle_files")
    op.drop_table("subtitle_files")

    op.drop_index("ix_video_renders_aspect_ratio", table_name="video_renders")
    op.drop_index("ix_video_renders_render_type", table_name="video_renders")
    op.drop_index("ix_video_renders_video_project_id", table_name="video_renders")
    op.drop_table("video_renders")

    op.drop_index("ix_video_assets_asset_id", table_name="video_assets")
    op.drop_index("ix_video_assets_video_scene_id", table_name="video_assets")
    op.drop_table("video_assets")

    op.drop_index("ix_video_scenes_primary_asset_id", table_name="video_scenes")
    op.drop_index("ix_video_scenes_scene_type", table_name="video_scenes")
    op.drop_index("ix_video_scenes_narrative_section", table_name="video_scenes")
    op.drop_index("ix_video_scenes_rank", table_name="video_scenes")
    op.drop_index("ix_video_scenes_video_project_id", table_name="video_scenes")
    op.drop_table("video_scenes")

    op.drop_index("ix_video_projects_status", table_name="video_projects")
    op.drop_index("ix_video_projects_template_type", table_name="video_projects")
    op.drop_index("ix_video_projects_narration_id", table_name="video_projects")
    op.drop_index("ix_video_projects_story_id", table_name="video_projects")
    op.drop_index("ix_video_projects_project_id", table_name="video_projects")
    op.drop_table("video_projects")

    op.drop_index("ix_video_templates_template_type", table_name="video_templates")
    op.drop_table("video_templates")
