# Sprint 2 additions — see docs/DATABASE.md

## New Tables

### `transcripts`
Linked to assets and projects. Stores transcript text, language, duration, confidence, status, and MinIO paths.

### `content_intelligence`
One record per transcript. Stores summary, sentiment, content_type, language, estimated_read_time.

### `keywords`, `topics`, `entity_mentions`
Child tables of `content_intelligence` for searchable structured metadata.

## Asset Extensions
- `extracted_audio_path` — MinIO key for FFmpeg-extracted WAV
- `processing_status` — `processing`, `completed`, `failed`

## Migration
```bash
cd backend
uv run alembic upgrade head
```
