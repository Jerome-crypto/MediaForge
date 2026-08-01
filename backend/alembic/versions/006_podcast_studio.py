"""Sprint 6: podcast studio tables."""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "006_podcast_studio"
down_revision: Union[str, None] = "005_storytelling_studio"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "podcasts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("knowledge_record_id", sa.Uuid(), nullable=False),
        sa.Column("story_id", sa.Uuid(), nullable=True),
        sa.Column("podcast_format", sa.String(length=64), nullable=False),
        sa.Column("audience", sa.String(length=64), nullable=False),
        sa.Column("template_type", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("progress_percent", sa.Integer(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["knowledge_record_id"], ["knowledge_records.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["story_id"], ["stories.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_podcasts_project_id", "podcasts", ["project_id"])
    op.create_index("ix_podcasts_knowledge_record_id", "podcasts", ["knowledge_record_id"])
    op.create_index("ix_podcasts_story_id", "podcasts", ["story_id"])
    op.create_index("ix_podcasts_podcast_format", "podcasts", ["podcast_format"])
    op.create_index("ix_podcasts_audience", "podcasts", ["audience"])
    op.create_index("ix_podcasts_template_type", "podcasts", ["template_type"])
    op.create_index("ix_podcasts_status", "podcasts", ["status"])

    op.create_table(
        "podcast_episodes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("podcast_id", sa.Uuid(), nullable=False),
        sa.Column("working_title", sa.String(length=512), nullable=True),
        sa.Column("title_options_json", sa.Text(), nullable=True),
        sa.Column("descriptions_json", sa.Text(), nullable=True),
        sa.Column("key_takeaways_json", sa.Text(), nullable=True),
        sa.Column("outline_json", sa.Text(), nullable=True),
        sa.Column("interview_questions_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["podcast_id"], ["podcasts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("podcast_id"),
    )
    op.create_index("ix_podcast_episodes_podcast_id", "podcast_episodes", ["podcast_id"])

    op.create_table(
        "podcast_scripts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("podcast_id", sa.Uuid(), nullable=False),
        sa.Column("script_type", sa.String(length=64), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("metadata_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["podcast_id"], ["podcasts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_podcast_scripts_podcast_id", "podcast_scripts", ["podcast_id"])
    op.create_index("ix_podcast_scripts_script_type", "podcast_scripts", ["script_type"])

    op.create_table(
        "podcast_chapters",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("podcast_id", sa.Uuid(), nullable=False),
        sa.Column("timestamp_label", sa.String(length=32), nullable=False),
        sa.Column("title", sa.String(length=512), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["podcast_id"], ["podcasts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_podcast_chapters_podcast_id", "podcast_chapters", ["podcast_id"])

    op.create_table(
        "podcast_show_notes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("podcast_id", sa.Uuid(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("metadata_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["podcast_id"], ["podcasts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_podcast_show_notes_podcast_id", "podcast_show_notes", ["podcast_id"])

    op.create_table(
        "podcast_scores",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("podcast_id", sa.Uuid(), nullable=False),
        sa.Column("structure", sa.Float(), nullable=False),
        sa.Column("clarity", sa.Float(), nullable=False),
        sa.Column("engagement", sa.Float(), nullable=False),
        sa.Column("flow", sa.Float(), nullable=False),
        sa.Column("audience_fit", sa.Float(), nullable=False),
        sa.Column("overall_score", sa.Float(), nullable=False),
        sa.Column("analysis_notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["podcast_id"], ["podcasts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_podcast_scores_podcast_id", "podcast_scores", ["podcast_id"])
    op.create_index("ix_podcast_scores_overall_score", "podcast_scores", ["overall_score"])


def downgrade() -> None:
    op.drop_index("ix_podcast_scores_overall_score", table_name="podcast_scores")
    op.drop_index("ix_podcast_scores_podcast_id", table_name="podcast_scores")
    op.drop_table("podcast_scores")

    op.drop_index("ix_podcast_show_notes_podcast_id", table_name="podcast_show_notes")
    op.drop_table("podcast_show_notes")

    op.drop_index("ix_podcast_chapters_podcast_id", table_name="podcast_chapters")
    op.drop_table("podcast_chapters")

    op.drop_index("ix_podcast_scripts_script_type", table_name="podcast_scripts")
    op.drop_index("ix_podcast_scripts_podcast_id", table_name="podcast_scripts")
    op.drop_table("podcast_scripts")

    op.drop_index("ix_podcast_episodes_podcast_id", table_name="podcast_episodes")
    op.drop_table("podcast_episodes")

    op.drop_index("ix_podcasts_status", table_name="podcasts")
    op.drop_index("ix_podcasts_template_type", table_name="podcasts")
    op.drop_index("ix_podcasts_audience", table_name="podcasts")
    op.drop_index("ix_podcasts_podcast_format", table_name="podcasts")
    op.drop_index("ix_podcasts_story_id", table_name="podcasts")
    op.drop_index("ix_podcasts_knowledge_record_id", table_name="podcasts")
    op.drop_index("ix_podcasts_project_id", table_name="podcasts")
    op.drop_table("podcasts")
