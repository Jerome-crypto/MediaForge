"""Make generated_content.knowledge_record_id nullable."""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "010_nullable_knowledge_record"
down_revision: Union[str, None] = "009_media_intelligence"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "generated_content",
        "knowledge_record_id",
        existing_type=sa.Uuid(),
        nullable=True,
    )


def downgrade() -> None:
    op.alter_column(
        "generated_content",
        "knowledge_record_id",
        existing_type=sa.Uuid(),
        nullable=False,
    )
