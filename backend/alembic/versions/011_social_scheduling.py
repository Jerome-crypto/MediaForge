"""Create social_accounts and social_publications tables with scheduled_at support."""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "011_social_scheduling"
down_revision: Union[str, None] = "010_nullable_knowledge_record"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create social_accounts if not existing
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    tables = inspector.get_table_names()

    if "social_accounts" not in tables:
        op.create_table(
            "social_accounts",
            sa.Column("id", sa.Uuid(), nullable=False),
            sa.Column("user_id", sa.Uuid(), nullable=False),
            sa.Column("platform", sa.String(length=32), nullable=False),
            sa.Column("account_name", sa.String(length=255), nullable=False),
            sa.Column("handle", sa.String(length=128), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="connected"),
            sa.Column("access_token", sa.Text(), nullable=True),
            sa.Column("avatar_url", sa.String(length=512), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_social_accounts_user_id"), "social_accounts", ["user_id"], unique=False)
        op.create_index(op.f("ix_social_accounts_platform"), "social_accounts", ["platform"], unique=False)

    if "social_publications" not in tables:
        op.create_table(
            "social_publications",
            sa.Column("id", sa.Uuid(), nullable=False),
            sa.Column("project_id", sa.Uuid(), nullable=False),
            sa.Column("content_id", sa.Uuid(), nullable=True),
            sa.Column("social_account_id", sa.Uuid(), nullable=False),
            sa.Column("platform", sa.String(length=32), nullable=False),
            sa.Column("post_text", sa.Text(), nullable=False),
            sa.Column("post_url", sa.String(length=512), nullable=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="published"),
            sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["social_account_id"], ["social_accounts.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_social_publications_project_id"), "social_publications", ["project_id"], unique=False)
        op.create_index(op.f("ix_social_publications_social_account_id"), "social_publications", ["social_account_id"], unique=False)
        op.create_index(op.f("ix_social_publications_scheduled_at"), "social_publications", ["scheduled_at"], unique=False)
    else:
        columns = [c["name"] for c in inspector.get_columns("social_publications")]
        if "scheduled_at" not in columns:
            op.add_column("social_publications", sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=True))
            op.create_index(op.f("ix_social_publications_scheduled_at"), "social_publications", ["scheduled_at"], unique=False)


def downgrade() -> None:
    op.drop_table("social_publications")
    op.drop_table("social_accounts")
