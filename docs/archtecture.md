# MediaForge Architecture Document

Version: 1.0

Status: Foundational Architecture

---

# 1. Architectural Principles

MediaForge is designed as an AI-first content production platform.

The architecture must prioritize:

* Modularity
* Scalability
* Maintainability
* Extensibility
* Open-source compatibility
* Offline/self-hosted deployment

The platform must support future AI studios without requiring major rewrites.

Examples:

* Podcast Studio
* Storytelling Studio
* Documentary Studio
* Voice Studio
* Translation Studio

All future modules should plug into existing workflows.

---

# 2. High-Level Architecture

```text
┌─────────────────────────────┐
│        Next.js PWA          │
└──────────────┬──────────────┘
               │
               ▼
┌─────────────────────────────┐
│        FastAPI API          │
└──────────────┬──────────────┘
               │
       ┌───────┼────────┐
       ▼       ▼        ▼

 Authentication Projects Assets

       ▼       ▼        ▼

┌─────────────────────────────┐
│        PostgreSQL           │
└─────────────────────────────┘

               │

               ▼

┌─────────────────────────────┐
│           MinIO             │
└─────────────────────────────┘

               │

               ▼

┌─────────────────────────────┐
│      Redis + Dramatiq       │
└─────────────────────────────┘

               │

               ▼

┌─────────────────────────────┐
│      AI Processing Layer    │
└─────────────────────────────┘

       ▼       ▼       ▼

    Whisper  Qwen   FFmpeg

       ▼       ▼       ▼

┌─────────────────────────────┐
│      Output Generation      │
└─────────────────────────────┘
```

---

# 3. Frontend Architecture

Technology Stack:

* Next.js
* TypeScript
* TailwindCSS
* ShadCN UI
* Zustand
* React Query

Pattern:

Feature-Based Structure

```text
frontend/

src/

app/

components/

features/

projects/

auth/

generation/

assets/

templates/

lib/

hooks/

services/

types/
```

Responsibilities:

Frontend handles:

* UI rendering
* User interaction
* Uploads
* Progress monitoring
* Workspace management

Frontend does not perform AI processing.

---

# 4. Backend Architecture

Technology Stack:

* FastAPI
* SQLAlchemy 2
* Alembic
* PostgreSQL
* Redis
* Dramatiq

Architecture Style:

Clean Architecture

Layers:

```text
Presentation Layer

↓

Application Layer

↓

Domain Layer

↓

Infrastructure Layer
```

---

# 5. Backend Folder Structure

```text
backend/

app/

api/

core/

auth/

users/

projects/

assets/

jobs/

transcripts/

generation/

outputs/

templates/

agents/

services/

repositories/

models/

schemas/

workers/

storage/

ai/

tests/
```

---

# 6. Module Responsibilities

## Auth Module

Responsibilities:

* Registration
* Login
* JWT management
* Password reset

Owns:

* User entity

---

## Project Module

Responsibilities:

* Create projects
* Update projects
* Project lifecycle

Owns:

* Project entity

---

## Asset Module

Responsibilities:

* Uploads
* Metadata
* Storage references

Owns:

* Asset entity

---

## Transcript Module

Responsibilities:

* Whisper processing
* Transcript management

Owns:

* Transcript entity

---

## Generation Module

Responsibilities:

* AI requests
* Content generation

Owns:

* Generation jobs

---

## Output Module

Responsibilities:

* Generated content
* Export management

Owns:

* Output entity

---

# 7. Database Design Philosophy

Database is the source of truth.

Generated assets must be reproducible.

Every output must be traceable to:

* Project
* Input asset
* Generation request
* AI model version

No generated content should exist without metadata.

---

# 8. Core Entities

## Users

```text
id
name
email
password_hash
role
created_at
```

---

## Projects

```text
id
owner_id
title
description
status
created_at
updated_at
```

---

## Assets

```text
id
project_id
file_name
file_type
storage_path
size
uploaded_at
```

---

## Transcripts

```text
id
asset_id
content
language
created_at
```

---

## Generations

```text
id
project_id
generation_type
status
started_at
completed_at
```

---

## Outputs

```text
id
generation_id
output_type
content
created_at
```

---

# 9. Storage Architecture

Primary Storage:

MinIO

Buckets:

```text
uploads

transcripts

outputs

exports

voices

templates
```

File URLs should never be exposed directly.

Use signed URLs.

---

# 10. AI Processing Layer

All AI processing occurs asynchronously.

Workflow:

```text
Upload

↓

Queue Job

↓

Process

↓

Store Results

↓

Notify Frontend
```

Never execute long AI tasks in request-response cycles.

---

# 11. AI Services

## Whisper Service

Responsibilities:

* Audio transcription
* Video transcription

Outputs:

* Transcript

---

## LLM Service

Initial Model:

Qwen

Responsibilities:

* Summaries
* Insights
* Content generation

Outputs:

* Text assets

---

## FFmpeg Service

Responsibilities:

* Audio extraction
* Video conversion
* Clip generation

Outputs:

* Media assets

---

## OpenCV Service

Responsibilities:

* Scene detection
* Frame extraction
* Content analysis

Outputs:

* Video metadata

---

# 12. Job Queue Architecture

Redis + Dramatiq

Job Types:

```text
transcription

summarization

social_generation

blog_generation

video_analysis

clip_generation

story_generation
```

Jobs must:

* Retry safely
* Be idempotent
* Support monitoring

---

# 13. Agent Architecture (Future)

Agent Layer must be isolated.

Future Structure:

```text
agents/

director_agent/

story_agent/

social_agent/

podcast_agent/

translation_agent/
```

Agents should communicate through structured messages.

Never allow direct database access.

Agents use services only.

---

# 14. API Design Standards

REST API

Versioned

Example:

```text
/api/v1/auth

/api/v1/projects

/api/v1/assets

/api/v1/transcripts

/api/v1/generation

/api/v1/outputs
```

Standards:

* OpenAPI
* Pydantic v2
* Typed responses

---

# 15. Security Standards

Passwords:

Argon2

Authentication:

JWT

Authorization:

Role-Based Access Control

Uploads:

Virus scanning ready

Signed URLs

Rate limiting

Audit logging

---

# 16. Testing Strategy

Required:

Unit Tests

Integration Tests

API Tests

AI Service Tests

Coverage Target:

80%+

---

# 17. Observability

Logging:

Structured JSON Logs

Monitoring:

Prometheus-ready

Metrics:

* Processing time
* Queue size
* Generation success rate
* AI model latency

---

# 18. Scalability Strategy

Horizontal Scaling Targets

API Layer

Background Workers

AI Workers

Storage Layer

Each component must scale independently.

---

# 19. Future Expansion Principles

Future studios must:

* Register themselves as generation providers.
* Reuse existing project architecture.
* Reuse existing asset storage.
* Reuse generation pipeline.

No future module should require database redesign.

---

# 20. Architecture Rule

MediaForge is a content production platform.

Business logic belongs in services.

AI logic belongs in AI services.

Routes remain thin.

Database models remain simple.

No AI logic may exist inside API routes.
