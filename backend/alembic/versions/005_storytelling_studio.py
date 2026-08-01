"""Sprint 5: storytelling studio tables."""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "005_storytelling_studio"
down_revision: Union[str, None] = "004_content_studio"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "stories",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("knowledge_record_id", sa.Uuid(), nullable=False),
        sa.Column("story_type", sa.String(length=64), nullable=False),
        sa.Column("audience", sa.String(length=64), nullable=False),
        sa.Column("framework_type", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("progress_percent", sa.Integer(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("arc_beginning", sa.Text(), nullable=True),
        sa.Column("arc_conflict", sa.Text(), nullable=True),
        sa.Column("arc_challenge", sa.Text(), nullable=True),
        sa.Column("arc_action", sa.Text(), nullable=True),
        sa.Column("arc_result", sa.Text(), nullable=True),
        sa.Column("arc_future_direction", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["knowledge_record_id"], ["knowledge_records.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_stories_project_id", "stories", ["project_id"])
    op.create_index("ix_stories_knowledge_record_id", "stories", ["knowledge_record_id"])
    op.create_index("ix_stories_story_type", "stories", ["story_type"])
    op.create_index("ix_stories_audience", "stories", ["audience"])
    op.create_index("ix_stories_framework_type", "stories", ["framework_type"])
    op.create_index("ix_stories_status", "stories", ["status"])

    op.create_table(
        "story_versions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("story_id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.String(length=32), nullable=False),
        sa.Column("title", sa.String(length=512), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("metadata_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["story_id"], ["stories.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_story_versions_story_id", "story_versions", ["story_id"])
    op.create_index("ix_story_versions_version", "story_versions", ["version"])

    op.create_table(
        "story_frameworks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("framework_type", sa.String(length=64), nullable=False),
        sa.Column("template_text", sa.Text(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_index("ix_story_frameworks_framework_type", "story_frameworks", ["framework_type"])

    op.create_table(
        "story_quotes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("story_id", sa.Uuid(), nullable=False),
        sa.Column("quote_type", sa.String(length=64), nullable=False),
        sa.Column("quote_text", sa.Text(), nullable=False),
        sa.Column("speaker", sa.String(length=256), nullable=True),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["story_id"], ["stories.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_story_quotes_story_id", "story_quotes", ["story_id"])
    op.create_index("ix_story_quotes_quote_type", "story_quotes", ["quote_type"])

    op.create_table(
        "story_scores",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("story_id", sa.Uuid(), nullable=False),
        sa.Column("clarity", sa.Float(), nullable=False),
        sa.Column("emotional_strength", sa.Float(), nullable=False),
        sa.Column("narrative_flow", sa.Float(), nullable=False),
        sa.Column("persuasiveness", sa.Float(), nullable=False),
        sa.Column("completeness", sa.Float(), nullable=False),
        sa.Column("overall_score", sa.Float(), nullable=False),
        sa.Column("analysis_notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["story_id"], ["stories.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_story_scores_story_id", "story_scores", ["story_id"])
    op.create_index("ix_story_scores_overall_score", "story_scores", ["overall_score"])


def downgrade() -> None:
    op.drop_index("ix_story_scores_overall_score", table_name="story_scores")
    op.drop_index("ix_story_scores_story_id", table_name="story_scores")
    op.drop_table("story_scores")

    op.drop_index("ix_story_quotes_quote_type", table_name="story_quotes")
    op.drop_index("ix_story_quotes_story_id", table_name="story_quotes")
    op.drop_table("story_quotes")

    op.drop_index("ix_story_frameworks_framework_type", table_name="story_frameworks")
    op.drop_table("story_frameworks")

    op.drop_index("ix_story_versions_version", table_name="story_versions")
    op.drop_index("ix_story_versions_story_id", table_name="story_versions")
    op.drop_table("story_versions")

    op.drop_index("ix_stories_status", table_name="stories")
    op.drop_index("ix_stories_framework_type", table_name="stories")
    op.drop_index("ix_stories_audience", table_name="stories")
    op.drop_index("ix_stories_story_type", table_name="stories")
    op.drop_index("ix_stories_knowledge_record_id", table_name="stories")
    op.drop_index("ix_stories_project_id", table_name="stories")
    op.drop_table("stories")
