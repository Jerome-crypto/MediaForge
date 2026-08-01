"""Sprint 7: voice studio foundation tables."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "007_voice_studio"
down_revision: Union[str, None] = "006_podcast_studio"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _voice_seed_rows() -> list[dict]:
  """Default English voice library (Kokoro primary, Piper fallback)."""
  profiles = [
      ("Professional Narrator", "male", "professional_narrator", "kokoro", "am_adam"),
      ("Warm Storyteller", "female", "warm_storyteller", "kokoro", "af_heart"),
      ("Community Leader", "female", "community_leader", "kokoro", "af_bella"),
      ("News Reporter", "male", "news_reporter", "kokoro", "am_michael"),
      ("Educator", "female", "educator", "kokoro", "af_sarah"),
      ("Documentary Narrator", "male", "documentary_narrator", "kokoro", "am_echo"),
      ("Motivational Speaker", "male", "motivational_speaker", "kokoro", "am_fenrir"),
      ("Piper Professional", "male", "professional_narrator", "piper", "en_US-lessac-medium"),
      ("Piper Warm", "female", "warm_storyteller", "piper", "en_US-amy-medium"),
  ]
  rows = []
  for name, gender, profile, engine, engine_voice_id in profiles:
      rows.append(
          {
              "id": str(uuid.uuid4()),
              "name": name,
              "language": "en",
              "gender": gender,
              "description": f"{name} — {profile.replace('_', ' ')}",
              "engine": engine,
              "engine_voice_id": engine_voice_id,
              "profile_type": profile,
              "sample_path": None,
              "status": "active",
          }
      )
  return rows


def upgrade() -> None:
    op.create_table(
        "voices",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("language", sa.String(length=16), nullable=False),
        sa.Column("gender", sa.String(length=32), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("engine", sa.String(length=32), nullable=False),
        sa.Column("engine_voice_id", sa.String(length=128), nullable=False),
        sa.Column("profile_type", sa.String(length=64), nullable=False),
        sa.Column("sample_path", sa.String(length=1024), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_voices_language", "voices", ["language"])
    op.create_index("ix_voices_engine", "voices", ["engine"])
    op.create_index("ix_voices_profile_type", "voices", ["profile_type"])
    op.create_index("ix_voices_status", "voices", ["status"])

    op.create_table(
        "narrations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("voice_id", sa.Uuid(), nullable=False),
        sa.Column("source_type", sa.String(length=64), nullable=False),
        sa.Column("narration_style", sa.String(length=64), nullable=False),
        sa.Column("source_text", sa.Text(), nullable=True),
        sa.Column("story_id", sa.Uuid(), nullable=True),
        sa.Column("podcast_id", sa.Uuid(), nullable=True),
        sa.Column("generated_content_id", sa.Uuid(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("progress_percent", sa.Integer(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["generated_content_id"], ["generated_content.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["podcast_id"], ["podcasts.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["story_id"], ["stories.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["voice_id"], ["voices.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_narrations_project_id", "narrations", ["project_id"])
    op.create_index("ix_narrations_voice_id", "narrations", ["voice_id"])
    op.create_index("ix_narrations_source_type", "narrations", ["source_type"])
    op.create_index("ix_narrations_narration_style", "narrations", ["narration_style"])
    op.create_index("ix_narrations_story_id", "narrations", ["story_id"])
    op.create_index("ix_narrations_podcast_id", "narrations", ["podcast_id"])
    op.create_index("ix_narrations_generated_content_id", "narrations", ["generated_content_id"])
    op.create_index("ix_narrations_status", "narrations", ["status"])

    op.create_table(
        "audio_assets",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("narration_id", sa.Uuid(), nullable=False),
        sa.Column("voice_id", sa.Uuid(), nullable=False),
        sa.Column("format", sa.String(length=16), nullable=False),
        sa.Column("storage_path", sa.String(length=1024), nullable=False),
        sa.Column("duration_seconds", sa.Float(), nullable=True),
        sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column("content_type", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["narration_id"], ["narrations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["voice_id"], ["voices.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_audio_assets_narration_id", "audio_assets", ["narration_id"])
    op.create_index("ix_audio_assets_voice_id", "audio_assets", ["voice_id"])
    op.create_index("ix_audio_assets_format", "audio_assets", ["format"])

    op.create_table(
        "narration_jobs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("narration_id", sa.Uuid(), nullable=False),
        sa.Column("job_type", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("progress_percent", sa.Integer(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["narration_id"], ["narrations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_narration_jobs_narration_id", "narration_jobs", ["narration_id"])
    op.create_index("ix_narration_jobs_job_type", "narration_jobs", ["job_type"])
    op.create_index("ix_narration_jobs_status", "narration_jobs", ["status"])

    voices = sa.table(
        "voices",
        sa.column("id", sa.Uuid()),
        sa.column("name", sa.String()),
        sa.column("language", sa.String()),
        sa.column("gender", sa.String()),
        sa.column("description", sa.Text()),
        sa.column("engine", sa.String()),
        sa.column("engine_voice_id", sa.String()),
        sa.column("profile_type", sa.String()),
        sa.column("sample_path", sa.String()),
        sa.column("status", sa.String()),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    now = datetime.now(timezone.utc)
    op.bulk_insert(
        voices,
        [
            {**row, "created_at": now, "updated_at": now}
            for row in _voice_seed_rows()
        ],
    )


def downgrade() -> None:
    op.drop_index("ix_narration_jobs_status", table_name="narration_jobs")
    op.drop_index("ix_narration_jobs_job_type", table_name="narration_jobs")
    op.drop_index("ix_narration_jobs_narration_id", table_name="narration_jobs")
    op.drop_table("narration_jobs")

    op.drop_index("ix_audio_assets_format", table_name="audio_assets")
    op.drop_index("ix_audio_assets_voice_id", table_name="audio_assets")
    op.drop_index("ix_audio_assets_narration_id", table_name="audio_assets")
    op.drop_table("audio_assets")

    op.drop_index("ix_narrations_status", table_name="narrations")
    op.drop_index("ix_narrations_generated_content_id", table_name="narrations")
    op.drop_index("ix_narrations_podcast_id", table_name="narrations")
    op.drop_index("ix_narrations_story_id", table_name="narrations")
    op.drop_index("ix_narrations_narration_style", table_name="narrations")
    op.drop_index("ix_narrations_source_type", table_name="narrations")
    op.drop_index("ix_narrations_voice_id", table_name="narrations")
    op.drop_index("ix_narrations_project_id", table_name="narrations")
    op.drop_table("narrations")

    op.drop_index("ix_voices_status", table_name="voices")
    op.drop_index("ix_voices_profile_type", table_name="voices")
    op.drop_index("ix_voices_engine", table_name="voices")
    op.drop_index("ix_voices_language", table_name="voices")
    op.drop_table("voices")
