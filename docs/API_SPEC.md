# MediaForge API Specification

Version: 1.1 (Sprint 3)

Base URL: `/api/v1`

Authentication: Bearer JWT (except register/login)

---

## Error Format

```json
{
  "error": {
    "code": "not_found",
    "message": "project not found"
  }
}
```

---

## Auth

### POST `/auth/register`

Register a new user.

**Request body:**

```json
{
  "name": "Jane Doe",
  "email": "jane@example.com",
  "password": "secure-password"
}
```

**Response:** `201 Created`

```json
{
  "id": "uuid",
  "name": "Jane Doe",
  "email": "jane@example.com",
  "role": "creator",
  "created_at": "2026-01-01T00:00:00Z"
}
```

---

### POST `/auth/login`

Authenticate and receive tokens.

**Request body:**

```json
{
  "email": "jane@example.com",
  "password": "secure-password"
}
```

**Response:** `200 OK`

```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "bearer",
  "expires_in": 900
}
```

---

### GET `/auth/me`

Return the authenticated user.

**Headers:** `Authorization: Bearer <access_token>`

**Response:** `200 OK` — same shape as register response.

---

## Projects

All project endpoints require authentication. Users may only access their own projects.

### POST `/projects`

**Request body:**

```json
{
  "title": "Q1 Campaign",
  "description": "Optional description"
}
```

**Response:** `201 Created`

```json
{
  "id": "uuid",
  "owner_id": "uuid",
  "title": "Q1 Campaign",
  "description": "Optional description",
  "status": "active",
  "created_at": "2026-01-01T00:00:00Z",
  "updated_at": "2026-01-01T00:00:00Z"
}
```

---

### GET `/projects`

List the authenticated user's active and archived projects.

**Query params:** `status` (optional: `active` | `archived`), `limit` (default 50), `offset` (default 0)

**Response:** `200 OK`

```json
{
  "items": [ /* project objects */ ],
  "total": 1,
  "limit": 50,
  "offset": 0
}
```

---

### GET `/projects/{id}`

**Response:** `200 OK` — single project object.

---

### PATCH `/projects/{id}`

**Request body (all fields optional):**

```json
{
  "title": "Updated title",
  "description": "Updated description",
  "status": "archived"
}
```

**Response:** `200 OK` — updated project object.

---

### DELETE `/projects/{id}`

Soft-deletes (archives) the project. Equivalent to `PATCH` with `status: archived`.

**Response:** `200 OK` — archived project object.

---

## Assets

All asset endpoints require authentication. Assets belong to projects owned by the user.

### POST `/assets/upload`

Upload a file to a project.

**Content-Type:** `multipart/form-data`

| Field       | Type   | Required |
| ----------- | ------ | -------- |
| file        | file   | yes      |
| project_id  | UUID   | yes      |

**Supported types:** video, audio, image, document (PDF, DOCX, TXT, etc.)

**Response:** `201 Created`

```json
{
  "id": "uuid",
  "project_id": "uuid",
  "file_name": "stored-name.mp4",
  "original_filename": "my-video.mp4",
  "file_type": "video",
  "mime_type": "video/mp4",
  "size": 1048576,
  "download_url": "https://...",
  "created_at": "2026-01-01T00:00:00Z"
}
```

`download_url` is a MinIO presigned URL (15-minute default expiry).

---

### GET `/assets/{id}`

**Response:** `200 OK` — asset object with fresh `download_url`.

---

### GET `/assets/project/{project_id}`

List assets for a project.

**Response:** `200 OK`

```json
{
  "items": [ /* asset objects */ ],
  "total": 1
}
```

---

## Transcripts (Sprint 2)

### GET `/transcripts/{id}`

Returns a single transcript (auth required, owner only).

### GET `/transcripts/project/{project_id}`

List transcripts for a project.

### GET `/transcripts/asset/{asset_id}`

List transcripts for an asset.

### DELETE `/transcripts/{id}`

Delete a transcript. Returns `204 No Content`.

---

## Content Intelligence (Sprint 2)

### GET `/intelligence/project/{project_id}`

List all content intelligence records for a project.

### GET `/intelligence/asset/{asset_id}`

Get the latest content intelligence record for an asset (summary, keywords, topics, entities, classification).

> **Note:** Sprint 3 introduces the Knowledge API as the canonical intelligence source. Content Intelligence remains for backward compatibility.

---

## Knowledge (Sprint 3)

Structured AI-generated understanding from transcripts. Future studios should consume knowledge records instead of raw transcripts.

### GET `/knowledge/{knowledge_id}`

Get a single knowledge record with all related data (summaries, keywords, topics, entities, audience, intent, takeaways, insights, quotes).

**Response:** `200 OK`

```json
{
  "id": "uuid",
  "asset_id": "uuid",
  "project_id": "uuid",
  "transcript_id": "uuid",
  "short_summary": "...",
  "medium_summary": "...",
  "detailed_summary": "...",
  "sentiment": "positive",
  "content_type": "podcast",
  "language": "en",
  "complexity_level": "intermediate",
  "audience_level": "beginner",
  "status": "completed",
  "progress_percent": 100,
  "audience_profile": { "audience_type": "business" },
  "content_intent": { "primary_intent": "educate" },
  "keywords": [{ "id": "uuid", "keyword": "entrepreneurship", "rank": 1, "score": 0.95 }],
  "topics": [{ "id": "uuid", "topic": "Business Development", "is_primary": true }],
  "entities": [{ "id": "uuid", "entity_type": "person", "name": "Jane Doe", "context": null }],
  "key_takeaways": [{ "id": "uuid", "takeaway": "Growth is key", "rank": 1 }],
  "insights": [{ "id": "uuid", "insight_type": "action_item", "content": "Follow up", "rank": 1 }],
  "quotes": [{ "id": "uuid", "quote_text": "Innovation drives success", "speaker": "Host", "rank": 1 }]
}
```

---

### GET `/knowledge/asset/{asset_id}`

Get the latest knowledge record for an asset.

---

### GET `/knowledge/project/{project_id}`

List all knowledge records for a project.

**Response:** `200 OK`

```json
{
  "items": [ /* knowledge record objects */ ],
  "total": 1
}
```

---

### POST `/knowledge/{knowledge_id}/regenerate`

Regenerate specific knowledge components without re-transcribing media.

**Request body:**

```json
{
  "components": ["summary", "keywords", "topics", "entities", "classification", "insights"]
}
```

Allowed components: `summary`, `keywords`, `topics`, `entities`, `classification`, `insights`.

**Response:** `200 OK` — updated knowledge record object.

---

## Pipeline (automatic)

When an audio or video asset is uploaded, MediaForge automatically enqueues:

1. **Video:** audio extraction (FFmpeg) → transcription (Whisper) → knowledge generation (Ollama/Qwen)
2. **Audio:** transcription → knowledge generation

No manual trigger required. Knowledge generation produces short/medium/detailed summaries, keywords, topics, entities, audience profile, content intent, takeaways, insights, and quotes.

---

## Health

### GET `/health`

**Response:** `200 OK`

```json
{
  "status": "ok",
  "app": "MediaForge",
  "version": "0.1.0"
}
```
