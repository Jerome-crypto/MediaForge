"""Create brand_profiles table for Brand Studio."""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "012_brand_profiles"
down_revision: Union[str, None] = "4915138c92c3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    tables = inspector.get_table_names()

    if "brand_profiles" not in tables:
        op.create_table(
            "brand_profiles",
            sa.Column("id", sa.Uuid(), nullable=False),
            sa.Column("user_id", sa.Uuid(), nullable=False),
            sa.Column("name", sa.String(length=255), nullable=False),
            sa.Column("tagline", sa.String(length=512), nullable=True),
            sa.Column("tone_of_voice", sa.String(length=128), nullable=False, server_default="Inspirational & Engaging"),
            sa.Column("primary_color", sa.String(length=16), nullable=False, server_default="#15803D"),
            sa.Column("secondary_color", sa.String(length=16), nullable=False, server_default="#FACC15"),
            sa.Column("hashtags", sa.String(length=512), nullable=True),
            sa.Column("guidelines", sa.Text(), nullable=True),
            sa.Column("intro_text", sa.Text(), nullable=True),
            sa.Column("outro_text", sa.Text(), nullable=True),
            sa.Column("logo_storage_path", sa.String(length=1024), nullable=True),
            sa.Column("is_default", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_brand_profiles_user_id"), "brand_profiles", ["user_id"], unique=False)


def downgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    tables = inspector.get_table_names()

    if "brand_profiles" in tables:
        op.drop_table("brand_profiles")
