"""add_motion_graphics_music_mood_to_video_edit_jobs

Revision ID: 4915138c92c3
Revises: 011_social_scheduling
Create Date: 2026-09-09 23:58:11.899808

"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4915138c92c3'
down_revision: Union[str, None] = '011_social_scheduling'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _get_constraints(conn, table_name):
    """Return set of unique constraint names for a table."""
    inspector = sa.inspect(conn)
    return {c['name'] for c in inspector.get_unique_constraints(table_name)}


def _get_indexes(conn, table_name):
    """Return set of index names for a table."""
    inspector = sa.inspect(conn)
    return {i['name'] for i in inspector.get_indexes(table_name)}


def _drop_constraint_if_exists(conn, name, table, type_='unique'):
    if name in _get_constraints(conn, table):
        op.drop_constraint(name, table, type_=type_)


def _drop_index_if_exists(conn, name, table):
    if name in _get_indexes(conn, table):
        op.drop_index(name, table_name=table)


def _create_index_if_not_exists(conn, name, table, columns, unique=False):
    if name not in _get_indexes(conn, table):
        op.create_index(name, table, columns, unique=unique)


def upgrade() -> None:
    conn = op.get_bind()

    # ── audience_profiles ────────────────────────────────────────────────────
    _drop_constraint_if_exists(conn, 'audience_profiles_knowledge_record_id_key', 'audience_profiles')
    _create_index_if_not_exists(conn, 'ix_audience_profiles_knowledge_record_id', 'audience_profiles', ['knowledge_record_id'], unique=True)

    # ── content_intents ──────────────────────────────────────────────────────
    _drop_constraint_if_exists(conn, 'content_intents_knowledge_record_id_key', 'content_intents')
    _create_index_if_not_exists(conn, 'ix_content_intents_knowledge_record_id', 'content_intents', ['knowledge_record_id'], unique=True)

    # ── generated_content ────────────────────────────────────────────────────
    _drop_index_if_exists(conn, 'ix_generated_content_knowledge_type_tone', 'generated_content')

    # ── insights / key_takeaways / knowledge_* / quotes ─────────────────────
    _create_index_if_not_exists(conn, 'ix_insights_knowledge_record_id', 'insights', ['knowledge_record_id'])
    _create_index_if_not_exists(conn, 'ix_key_takeaways_knowledge_record_id', 'key_takeaways', ['knowledge_record_id'])
    _create_index_if_not_exists(conn, 'ix_knowledge_entities_entity_type', 'knowledge_entities', ['entity_type'])
    _create_index_if_not_exists(conn, 'ix_knowledge_entities_knowledge_record_id', 'knowledge_entities', ['knowledge_record_id'])
    _create_index_if_not_exists(conn, 'ix_knowledge_keywords_knowledge_record_id', 'knowledge_keywords', ['knowledge_record_id'])
    _create_index_if_not_exists(conn, 'ix_knowledge_topics_knowledge_record_id', 'knowledge_topics', ['knowledge_record_id'])
    _create_index_if_not_exists(conn, 'ix_quotes_knowledge_record_id', 'quotes', ['knowledge_record_id'])

    # ── media_intelligence_records ───────────────────────────────────────────
    # Earlier migration 009 created a plain UniqueConstraint('asset_id') with
    # Postgres default name "media_intelligence_records_asset_id_key".
    # It also created a plain index "ix_media_intelligence_records_asset_id".
    _drop_constraint_if_exists(conn, 'media_intelligence_records_asset_id_key', 'media_intelligence_records')
    _drop_index_if_exists(conn, 'ix_media_intelligence_records_asset_id', 'media_intelligence_records')
    _create_index_if_not_exists(conn, 'ix_media_intelligence_records_asset_id', 'media_intelligence_records', ['asset_id'], unique=True)

    # ── podcast_episodes ─────────────────────────────────────────────────────
    _drop_constraint_if_exists(conn, 'podcast_episodes_podcast_id_key', 'podcast_episodes')
    _drop_index_if_exists(conn, 'ix_podcast_episodes_podcast_id', 'podcast_episodes')
    _create_index_if_not_exists(conn, 'ix_podcast_episodes_podcast_id', 'podcast_episodes', ['podcast_id'], unique=True)

    # ── social_accounts / social_publications ────────────────────────────────
    _create_index_if_not_exists(conn, 'ix_social_accounts_status', 'social_accounts', ['status'])
    _create_index_if_not_exists(conn, 'ix_social_publications_content_id', 'social_publications', ['content_id'])
    _create_index_if_not_exists(conn, 'ix_social_publications_status', 'social_publications', ['status'])

    # ── video_edit_jobs ──────────────────────────────────────────────────────
    inspector = sa.inspect(conn)
    existing_cols = {c['name'] for c in inspector.get_columns('video_edit_jobs')}
    if 'motion_graphics_json' not in existing_cols:
        op.add_column('video_edit_jobs', sa.Column('motion_graphics_json', sa.Text(), nullable=True))
    if 'music_mood' not in existing_cols:
        op.add_column('video_edit_jobs', sa.Column('music_mood', sa.String(length=32), nullable=True))

    # ── video_templates ──────────────────────────────────────────────────────
    _drop_constraint_if_exists(conn, 'video_templates_template_type_key', 'video_templates')
    _drop_index_if_exists(conn, 'ix_video_templates_template_type', 'video_templates')
    _create_index_if_not_exists(conn, 'ix_video_templates_template_type', 'video_templates', ['template_type'], unique=True)


def downgrade() -> None:
    conn = op.get_bind()
    _drop_index_if_exists(conn, 'ix_video_templates_template_type', 'video_templates')
    op.drop_column('video_edit_jobs', 'music_mood')
    op.drop_column('video_edit_jobs', 'motion_graphics_json')
    _drop_index_if_exists(conn, 'ix_social_publications_status', 'social_publications')
    _drop_index_if_exists(conn, 'ix_social_publications_content_id', 'social_publications')
    _drop_index_if_exists(conn, 'ix_social_accounts_status', 'social_accounts')
    _drop_index_if_exists(conn, 'ix_quotes_knowledge_record_id', 'quotes')
    _drop_index_if_exists(conn, 'ix_podcast_episodes_podcast_id', 'podcast_episodes')
    _drop_index_if_exists(conn, 'ix_media_intelligence_records_asset_id', 'media_intelligence_records')
    _drop_index_if_exists(conn, 'ix_knowledge_topics_knowledge_record_id', 'knowledge_topics')
    _drop_index_if_exists(conn, 'ix_knowledge_keywords_knowledge_record_id', 'knowledge_keywords')
    _drop_index_if_exists(conn, 'ix_knowledge_entities_knowledge_record_id', 'knowledge_entities')
    _drop_index_if_exists(conn, 'ix_knowledge_entities_entity_type', 'knowledge_entities')
    _drop_index_if_exists(conn, 'ix_key_takeaways_knowledge_record_id', 'key_takeaways')
    _drop_index_if_exists(conn, 'ix_insights_knowledge_record_id', 'insights')
    _drop_index_if_exists(conn, 'ix_content_intents_knowledge_record_id', 'content_intents')
    _drop_index_if_exists(conn, 'ix_audience_profiles_knowledge_record_id', 'audience_profiles')
