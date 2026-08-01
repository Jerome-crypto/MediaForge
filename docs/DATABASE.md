# MediaForge Database Schema

Version: 1.1 (Sprint 3)

Status: Foundational + Knowledge Layer

---

## Overview

PostgreSQL is the source of truth. All entities use UUID primary keys and
UTC timestamps. Sprint 1 covers Users, Projects, and Assets. Sprint 2 adds
transcripts and legacy content intelligence. Sprint 3 adds the knowledge layer
as the canonical AI intelligence store.

---

## Entity Relationship Diagram

```text
users (1) ──< projects (1) ──< assets
                              │
                              ├──< transcripts (1) ──< knowledge_records (1)
                              │                              ├── audience_profiles
                              │                              ├── content_intents
                              │                              ├── knowledge_keywords
                              │                              ├── knowledge_topics
                              │                              ├── knowledge_entities
                              │                              ├── key_takeaways
                              │                              ├── insights
                              │                              └── quotes
                              └──< content_intelligence (legacy, Sprint 2)
```

---

## Tables

### `users`

| Column         | Type         | Constraints              |
| -------------- | ------------ | ------------------------ |
| id             | UUID         | PK, default uuid4        |
| name           | VARCHAR(255) | NOT NULL                 |
| email          | VARCHAR(320) | NOT NULL, UNIQUE         |
| password_hash  | VARCHAR(512) | NOT NULL                 |
| role           | VARCHAR(32)  | NOT NULL, default creator|
| created_at     | TIMESTAMPTZ  | NOT NULL                 |
| updated_at     | TIMESTAMPTZ  | NOT NULL                 |

**Indexes:** `ix_users_email` (unique)

**Roles:** `creator`, `organization_admin`, `team_member`

---

### `projects`

| Column      | Type         | Constraints                    |
| ----------- | ------------ | ------------------------------ |
| id          | UUID         | PK, default uuid4              |
| owner_id    | UUID         | FK → users.id, NOT NULL, CASCADE |
| title       | VARCHAR(255) | NOT NULL                       |
| description | TEXT         | NULL                           |
| status      | VARCHAR(32)  | NOT NULL, default active       |
| created_at  | TIMESTAMPTZ  | NOT NULL                       |
| updated_at  | TIMESTAMPTZ  | NOT NULL                       |

**Indexes:** `ix_projects_owner_id`

**Status values:** `active`, `archived`

---

### `assets`

| Column            | Type         | Constraints                       |
| ----------------- | ------------ | --------------------------------- |
| id                | UUID         | PK, default uuid4                 |
| project_id        | UUID         | FK → projects.id, NOT NULL, CASCADE |
| file_name         | VARCHAR(512) | NOT NULL                          |
| original_filename | VARCHAR(512) | NOT NULL                          |
| file_type         | VARCHAR(32)  | NOT NULL                          |
| mime_type         | VARCHAR(128) | NOT NULL                          |
| storage_path         | VARCHAR(1024)| NOT NULL                          |
| size                 | BIGINT       | NOT NULL                          |
| extracted_audio_path | VARCHAR(1024)| NULL (Sprint 2)                   |
| processing_status    | VARCHAR(32)  | NULL — processing/completed/failed|
| created_at           | TIMESTAMPTZ  | NOT NULL                          |
| updated_at           | TIMESTAMPTZ  | NOT NULL                          |

**Indexes:** `ix_assets_project_id`

**File types:** `video`, `audio`, `image`, `document`

---

### `transcripts` (Sprint 2)

| Column             | Type         | Constraints                       |
| ------------------ | ------------ | --------------------------------- |
| id                 | UUID         | PK                                |
| asset_id           | UUID         | FK → assets.id, CASCADE           |
| project_id         | UUID         | FK → projects.id, CASCADE         |
| language           | VARCHAR(16)  | NULL                              |
| content            | TEXT         | NULL                              |
| word_count         | INTEGER      | NULL                              |
| duration           | FLOAT        | NULL                              |
| confidence_score   | FLOAT        | NULL                              |
| status             | VARCHAR(32)  | pending/extracting_audio/transcribing/completed/failed |
| progress_percent   | INTEGER      | 0–100                             |
| error_message      | TEXT         | NULL                              |
| text_storage_path  | VARCHAR(1024)| MinIO path to raw transcript      |
| json_storage_path  | VARCHAR(1024)| MinIO path to JSON segments       |

---

### `content_intelligence` (Sprint 2)

| Column              | Type         | Constraints                |
| ------------------- | ------------ | -------------------------- |
| id                  | UUID         | PK                         |
| asset_id            | UUID         | FK → assets.id             |
| project_id          | UUID         | FK → projects.id           |
| transcript_id       | UUID         | FK → transcripts.id, UNIQUE|
| summary             | TEXT         | NULL                       |
| sentiment           | VARCHAR(32)  | NULL                       |
| content_type        | VARCHAR(64)  | interview/podcast/meeting/…|
| language            | VARCHAR(16)  | NULL                       |
| estimated_read_time | INTEGER      | minutes                    |
| status              | VARCHAR(32)  | pending/processing/completed/failed |
| generated_at        | TIMESTAMPTZ  | NOT NULL                   |

Child tables: `keywords`, `topics`, `entity_mentions` (all FK → content_intelligence.id)

---

### `knowledge_records` (Sprint 3)

Canonical structured intelligence for each transcript. One record per transcript.

| Column             | Type         | Constraints                       |
| ------------------ | ------------ | --------------------------------- |
| id                 | UUID         | PK                                |
| asset_id           | UUID         | FK → assets.id, CASCADE           |
| project_id         | UUID         | FK → projects.id, CASCADE         |
| transcript_id      | UUID         | FK → transcripts.id, UNIQUE       |
| short_summary      | TEXT         | NULL (~50 words)                  |
| medium_summary     | TEXT         | NULL (~200 words)                 |
| detailed_summary   | TEXT         | NULL (500+ words)                 |
| sentiment          | VARCHAR(32)  | NULL                              |
| content_type       | VARCHAR(64)  | NULL                              |
| language           | VARCHAR(16)  | NULL                              |
| complexity_level   | VARCHAR(32)  | beginner/intermediate/advanced    |
| audience_level     | VARCHAR(32)  | beginner/intermediate/advanced    |
| status             | VARCHAR(32)  | pending/processing/completed/failed |
| progress_percent   | INTEGER      | 0–100                             |
| error_message      | TEXT         | NULL                              |
| generated_at       | TIMESTAMPTZ  | NOT NULL                          |

**Indexes:** `ix_knowledge_records_asset_id`, `ix_knowledge_records_project_id`, `ix_knowledge_records_transcript_id` (unique)

---

### `audience_profiles` (Sprint 3)

| Column              | Type        | Constraints                    |
| ------------------- | ----------- | ------------------------------ |
| id                  | UUID        | PK                             |
| knowledge_record_id | UUID        | FK → knowledge_records.id, UNIQUE |
| audience_type       | VARCHAR(32) | ngo/business/school/church/creator/general |

---

### `content_intents` (Sprint 3)

| Column              | Type        | Constraints                    |
| ------------------- | ----------- | ------------------------------ |
| id                  | UUID        | PK                             |
| knowledge_record_id | UUID        | FK → knowledge_records.id, UNIQUE |
| primary_intent      | VARCHAR(32) | inform/educate/promote/fundraise/report/motivate/train/advocate |

---

### Knowledge child tables (Sprint 3)

| Table               | Purpose                                      |
| ------------------- | -------------------------------------------- |
| `knowledge_keywords`| Ranked keywords with optional score          |
| `knowledge_topics`  | Topics with `is_primary` flag                |
| `knowledge_entities`| Named entities (person, org, location, etc.) |
| `key_takeaways`     | Ranked key takeaways                         |
| `insights`          | Frequently mentioned ideas, action items, recommendations |
| `quotes`            | Important quotes with speaker/context        |

All child tables FK → `knowledge_records.id` with CASCADE delete.

---

## Future Tables

- `generations` — linked to projects
- `outputs` — linked to generations

See `docs/archtecture.md` section 8 for the full entity roadmap.

---

## Migration Commands

```bash
cd backend
uv run alembic upgrade head    # apply migrations
uv run alembic revision --autogenerate -m "description"  # new migration
uv run alembic downgrade -1    # rollback one step
```
