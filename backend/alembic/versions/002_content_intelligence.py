"""Sprint 2: transcripts, content intelligence, keywords, topics, entity mentions."""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "002_content_intelligence"
down_revision: Union[str, None] = "001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("assets", sa.Column("extracted_audio_path", sa.String(length=1024), nullable=True))
    op.add_column("assets", sa.Column("processing_status", sa.String(length=32), nullable=True))
    op.create_index(op.f("ix_assets_processing_status"), "assets", ["processing_status"], unique=False)

    op.create_table(
        "transcripts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("asset_id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("language", sa.String(length=16), nullable=True),
        sa.Column("content", sa.Text(), nullable=True),
        sa.Column("word_count", sa.Integer(), nullable=True),
        sa.Column("duration", sa.Float(), nullable=True),
        sa.Column("confidence_score", sa.Float(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("progress_percent", sa.Integer(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("text_storage_path", sa.String(length=1024), nullable=True),
        sa.Column("json_storage_path", sa.String(length=1024), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["asset_id"], ["assets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_transcripts_asset_id"), "transcripts", ["asset_id"], unique=False)
    op.create_index(op.f("ix_transcripts_project_id"), "transcripts", ["project_id"], unique=False)
    op.create_index(op.f("ix_transcripts_status"), "transcripts", ["status"], unique=False)

    op.create_table(
        "content_intelligence",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("asset_id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("transcript_id", sa.Uuid(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("sentiment", sa.String(length=32), nullable=True),
        sa.Column("content_type", sa.String(length=64), nullable=True),
        sa.Column("language", sa.String(length=16), nullable=True),
        sa.Column("estimated_read_time", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["asset_id"], ["assets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["transcript_id"], ["transcripts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("transcript_id"),
    )
    op.create_index(
        op.f("ix_content_intelligence_asset_id"),
        "content_intelligence",
        ["asset_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_content_intelligence_project_id"),
        "content_intelligence",
        ["project_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_content_intelligence_content_type"),
        "content_intelligence",
        ["content_type"],
        unique=False,
    )
    op.create_index(
        op.f("ix_content_intelligence_status"),
        "content_intelligence",
        ["status"],
        unique=False,
    )

    op.create_table(
        "keywords",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("content_intelligence_id", sa.Uuid(), nullable=False),
        sa.Column("keyword", sa.String(length=128), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("score", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(
            ["content_intelligence_id"], ["content_intelligence.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_keywords_content_intelligence_id"),
        "keywords",
        ["content_intelligence_id"],
        unique=False,
    )
    op.create_index(op.f("ix_keywords_keyword"), "keywords", ["keyword"], unique=False)

    op.create_table(
        "topics",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("content_intelligence_id", sa.Uuid(), nullable=False),
        sa.Column("topic", sa.String(length=256), nullable=False),
        sa.Column("is_primary", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(
            ["content_intelligence_id"], ["content_intelligence.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_topics_content_intelligence_id"),
        "topics",
        ["content_intelligence_id"],
        unique=False,
    )
    op.create_index(op.f("ix_topics_topic"), "topics", ["topic"], unique=False)

    op.create_table(
        "entity_mentions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("content_intelligence_id", sa.Uuid(), nullable=False),
        sa.Column("entity_type", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=256), nullable=False),
        sa.Column("context", sa.String(length=512), nullable=True),
        sa.ForeignKeyConstraint(
            ["content_intelligence_id"], ["content_intelligence.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_entity_mentions_content_intelligence_id"),
        "entity_mentions",
        ["content_intelligence_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_entity_mentions_entity_type"),
        "entity_mentions",
        ["entity_type"],
        unique=False,
    )
    op.create_index(op.f("ix_entity_mentions_name"), "entity_mentions", ["name"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_entity_mentions_name"), table_name="entity_mentions")
    op.drop_index(op.f("ix_entity_mentions_entity_type"), table_name="entity_mentions")
    op.drop_index(
        op.f("ix_entity_mentions_content_intelligence_id"), table_name="entity_mentions"
    )
    op.drop_table("entity_mentions")

    op.drop_index(op.f("ix_topics_topic"), table_name="topics")
    op.drop_index(op.f("ix_topics_content_intelligence_id"), table_name="topics")
    op.drop_table("topics")

    op.drop_index(op.f("ix_keywords_keyword"), table_name="keywords")
    op.drop_index(op.f("ix_keywords_content_intelligence_id"), table_name="keywords")
    op.drop_table("keywords")

    op.drop_index(op.f("ix_content_intelligence_status"), table_name="content_intelligence")
    op.drop_index(op.f("ix_content_intelligence_content_type"), table_name="content_intelligence")
    op.drop_index(op.f("ix_content_intelligence_project_id"), table_name="content_intelligence")
    op.drop_index(op.f("ix_content_intelligence_asset_id"), table_name="content_intelligence")
    op.drop_table("content_intelligence")

    op.drop_index(op.f("ix_transcripts_status"), table_name="transcripts")
    op.drop_index(op.f("ix_transcripts_project_id"), table_name="transcripts")
    op.drop_index(op.f("ix_transcripts_asset_id"), table_name="transcripts")
    op.drop_table("transcripts")

    op.drop_index(op.f("ix_assets_processing_status"), table_name="assets")
    op.drop_column("assets", "processing_status")
    op.drop_column("assets", "extracted_audio_path")
