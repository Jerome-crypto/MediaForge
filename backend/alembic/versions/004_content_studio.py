"""Sprint 4: content repurposing studio tables."""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "004_content_studio"
down_revision: Union[str, None] = "003_knowledge_layer"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "generated_content",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("knowledge_record_id", sa.Uuid(), nullable=False),
        sa.Column("content_type", sa.String(length=64), nullable=False),
        sa.Column("tone", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("progress_percent", sa.Integer(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["knowledge_record_id"], ["knowledge_records.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_generated_content_project_id", "generated_content", ["project_id"])
    op.create_index("ix_generated_content_knowledge_record_id", "generated_content", ["knowledge_record_id"])
    op.create_index("ix_generated_content_content_type", "generated_content", ["content_type"])
    op.create_index("ix_generated_content_status", "generated_content", ["status"])
    op.create_index(
        "ix_generated_content_knowledge_type_tone",
        "generated_content",
        ["knowledge_record_id", "content_type", "tone"],
    )

    op.create_table(
        "content_versions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("generated_content_id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.String(length=32), nullable=False),
        sa.Column("title", sa.String(length=512), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("metadata_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["generated_content_id"], ["generated_content.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_content_versions_generated_content_id", "content_versions", ["generated_content_id"])
    op.create_index("ix_content_versions_version", "content_versions", ["version"])

    op.create_table(
        "content_templates",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("content_type", sa.String(length=64), nullable=False),
        sa.Column("prompt_file", sa.String(length=128), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_index("ix_content_templates_content_type", "content_templates", ["content_type"])

    op.create_table(
        "generation_logs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("knowledge_record_id", sa.Uuid(), nullable=False),
        sa.Column("generated_content_id", sa.Uuid(), nullable=True),
        sa.Column("job_type", sa.String(length=64), nullable=False),
        sa.Column("idempotency_key", sa.String(length=128), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("progress_percent", sa.Integer(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["generated_content_id"], ["generated_content.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["knowledge_record_id"], ["knowledge_records.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("idempotency_key"),
    )
    op.create_index("ix_generation_logs_knowledge_record_id", "generation_logs", ["knowledge_record_id"])
    op.create_index("ix_generation_logs_generated_content_id", "generation_logs", ["generated_content_id"])
    op.create_index("ix_generation_logs_job_type", "generation_logs", ["job_type"])
    op.create_index("ix_generation_logs_status", "generation_logs", ["status"])

    templates = sa.table(
        "content_templates",
        sa.column("id", sa.Uuid()),
        sa.column("name", sa.String()),
        sa.column("content_type", sa.String()),
        sa.column("prompt_file", sa.String()),
        sa.column("description", sa.Text()),
        sa.column("is_active", sa.Boolean()),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    import uuid
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc)
    op.bulk_insert(
        templates,
        [
            {
                "id": str(uuid.uuid4()),
                "name": "facebook_default",
                "content_type": "facebook_post",
                "prompt_file": "facebook",
                "description": "Facebook post generator",
                "is_active": True,
                "created_at": now,
                "updated_at": now,
            },
            {
                "id": str(uuid.uuid4()),
                "name": "linkedin_default",
                "content_type": "linkedin_post",
                "prompt_file": "linkedin",
                "description": "LinkedIn post generator",
                "is_active": True,
                "created_at": now,
                "updated_at": now,
            },
            {
                "id": str(uuid.uuid4()),
                "name": "x_default",
                "content_type": "x_post",
                "prompt_file": "x_post",
                "description": "X (Twitter) post generator",
                "is_active": True,
                "created_at": now,
                "updated_at": now,
            },
            {
                "id": str(uuid.uuid4()),
                "name": "instagram_default",
                "content_type": "instagram_caption",
                "prompt_file": "instagram",
                "description": "Instagram caption generator",
                "is_active": True,
                "created_at": now,
                "updated_at": now,
            },
            {
                "id": str(uuid.uuid4()),
                "name": "blog_default",
                "content_type": "blog_article",
                "prompt_file": "blog",
                "description": "Blog article generator",
                "is_active": True,
                "created_at": now,
                "updated_at": now,
            },
            {
                "id": str(uuid.uuid4()),
                "name": "impact_story_default",
                "content_type": "impact_story",
                "prompt_file": "impact_story",
                "description": "NGO impact story generator",
                "is_active": True,
                "created_at": now,
                "updated_at": now,
            },
            {
                "id": str(uuid.uuid4()),
                "name": "donor_update_default",
                "content_type": "donor_update",
                "prompt_file": "donor_update",
                "description": "Donor update generator",
                "is_active": True,
                "created_at": now,
                "updated_at": now,
            },
        ],
    )


def downgrade() -> None:
    op.drop_index("ix_generation_logs_status", table_name="generation_logs")
    op.drop_index("ix_generation_logs_job_type", table_name="generation_logs")
    op.drop_index("ix_generation_logs_generated_content_id", table_name="generation_logs")
    op.drop_index("ix_generation_logs_knowledge_record_id", table_name="generation_logs")
    op.drop_table("generation_logs")

    op.drop_index("ix_content_templates_content_type", table_name="content_templates")
    op.drop_table("content_templates")

    op.drop_index("ix_content_versions_version", table_name="content_versions")
    op.drop_index("ix_content_versions_generated_content_id", table_name="content_versions")
    op.drop_table("content_versions")

    op.drop_index("ix_generated_content_knowledge_type_tone", table_name="generated_content")
    op.drop_index("ix_generated_content_status", table_name="generated_content")
    op.drop_index("ix_generated_content_content_type", table_name="generated_content")
    op.drop_index("ix_generated_content_knowledge_record_id", table_name="generated_content")
    op.drop_index("ix_generated_content_project_id", table_name="generated_content")
    op.drop_table("generated_content")
