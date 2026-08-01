"""Sprint 3: knowledge layer tables."""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "003_knowledge_layer"
down_revision: Union[str, None] = "002_content_intelligence"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "knowledge_records",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("asset_id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("transcript_id", sa.Uuid(), nullable=False),
        sa.Column("short_summary", sa.Text(), nullable=True),
        sa.Column("medium_summary", sa.Text(), nullable=True),
        sa.Column("detailed_summary", sa.Text(), nullable=True),
        sa.Column("sentiment", sa.String(length=32), nullable=True),
        sa.Column("content_type", sa.String(length=64), nullable=True),
        sa.Column("language", sa.String(length=16), nullable=True),
        sa.Column("complexity_level", sa.String(length=32), nullable=True),
        sa.Column("audience_level", sa.String(length=32), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("progress_percent", sa.Integer(), nullable=False),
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
    op.create_index("ix_knowledge_records_asset_id", "knowledge_records", ["asset_id"])
    op.create_index("ix_knowledge_records_project_id", "knowledge_records", ["project_id"])
    op.create_index("ix_knowledge_records_status", "knowledge_records", ["status"])
    op.create_index("ix_knowledge_records_content_type", "knowledge_records", ["content_type"])

    op.create_table(
        "audience_profiles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("knowledge_record_id", sa.Uuid(), nullable=False),
        sa.Column("audience_type", sa.String(length=32), nullable=False),
        sa.ForeignKeyConstraint(["knowledge_record_id"], ["knowledge_records.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("knowledge_record_id"),
    )
    op.create_index("ix_audience_profiles_audience_type", "audience_profiles", ["audience_type"])

    op.create_table(
        "content_intents",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("knowledge_record_id", sa.Uuid(), nullable=False),
        sa.Column("primary_intent", sa.String(length=32), nullable=False),
        sa.ForeignKeyConstraint(["knowledge_record_id"], ["knowledge_records.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("knowledge_record_id"),
    )
    op.create_index("ix_content_intents_primary_intent", "content_intents", ["primary_intent"])

    op.create_table(
        "knowledge_keywords",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("knowledge_record_id", sa.Uuid(), nullable=False),
        sa.Column("keyword", sa.String(length=128), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("score", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(["knowledge_record_id"], ["knowledge_records.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_knowledge_keywords_keyword", "knowledge_keywords", ["keyword"])

    op.create_table(
        "knowledge_topics",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("knowledge_record_id", sa.Uuid(), nullable=False),
        sa.Column("topic", sa.String(length=256), nullable=False),
        sa.Column("is_primary", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["knowledge_record_id"], ["knowledge_records.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_knowledge_topics_topic", "knowledge_topics", ["topic"])

    op.create_table(
        "knowledge_entities",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("knowledge_record_id", sa.Uuid(), nullable=False),
        sa.Column("entity_type", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=256), nullable=False),
        sa.Column("context", sa.String(length=512), nullable=True),
        sa.ForeignKeyConstraint(["knowledge_record_id"], ["knowledge_records.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_knowledge_entities_name", "knowledge_entities", ["name"])

    op.create_table(
        "key_takeaways",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("knowledge_record_id", sa.Uuid(), nullable=False),
        sa.Column("takeaway", sa.Text(), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["knowledge_record_id"], ["knowledge_records.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "insights",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("knowledge_record_id", sa.Uuid(), nullable=False),
        sa.Column("insight_type", sa.String(length=64), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["knowledge_record_id"], ["knowledge_records.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_insights_insight_type", "insights", ["insight_type"])

    op.create_table(
        "quotes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("knowledge_record_id", sa.Uuid(), nullable=False),
        sa.Column("quote_text", sa.Text(), nullable=False),
        sa.Column("speaker", sa.String(length=256), nullable=True),
        sa.Column("context", sa.String(length=512), nullable=True),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["knowledge_record_id"], ["knowledge_records.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("quotes")
    op.drop_index("ix_insights_insight_type", table_name="insights")
    op.drop_table("insights")
    op.drop_table("key_takeaways")
    op.drop_index("ix_knowledge_entities_name", table_name="knowledge_entities")
    op.drop_table("knowledge_entities")
    op.drop_index("ix_knowledge_topics_topic", table_name="knowledge_topics")
    op.drop_table("knowledge_topics")
    op.drop_index("ix_knowledge_keywords_keyword", table_name="knowledge_keywords")
    op.drop_table("knowledge_keywords")
    op.drop_index("ix_content_intents_primary_intent", table_name="content_intents")
    op.drop_table("content_intents")
    op.drop_index("ix_audience_profiles_audience_type", table_name="audience_profiles")
    op.drop_table("audience_profiles")
    op.drop_index("ix_knowledge_records_content_type", table_name="knowledge_records")
    op.drop_index("ix_knowledge_records_status", table_name="knowledge_records")
    op.drop_index("ix_knowledge_records_project_id", table_name="knowledge_records")
    op.drop_index("ix_knowledge_records_asset_id", table_name="knowledge_records")
    op.drop_table("knowledge_records")
