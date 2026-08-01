# MediaForge

> Upload once. Create everywhere.

MediaForge is an AI-first content production platform. Turn raw media, documents,
recordings, and ideas into professional communication assets across social, blog,
podcast, video, and documentary formats.

This monorepo contains:

- `frontend/`   - Vite + React 18 + TypeScript + Tailwind 4 + shadcn/ui PWA.
- `backend/`    - FastAPI + SQLAlchemy 2 (async) + Alembic + Dramatiq workers.
- `infrastructure/` - Docker Compose for Postgres, MinIO, Redis, MailHog, Ollama.
- `docs/`       - Product Requirements Document and Architecture Document.

See `docs/prd.md` for the full module scope and `docs/archtecture.md` for the
architectural rules this repository follows.

---

## Stack

| Layer            | Choice                                                         |
| ---------------- | -------------------------------------------------------------- |
| Frontend         | Vite, React 18, TypeScript, Tailwind 4, shadcn/ui              |
| State / data     | Zustand (client state), React Query (server state)            |
| PWA              | vite-plugin-pwa (service worker, install prompt)               |
| API              | FastAPI, Pydantic v2, OpenAPI                                   |
| ORM / migrations | SQLAlchemy 2 (async, asyncpg), Alembic                         |
| Auth             | Argon2 hashing, JWT access + refresh, RBAC                     |
| Object storage   | MinIO / Cloudflare R2 (S3-compatible), signed URLs only        |
| Cache / queue    | Redis + Dramatiq                                               |
| Speech-to-text   | Groq Cloud Whisper API (fast & free) / local faster-whisper   |
| LLM              | Open-Source Cloud APIs (Groq, HuggingFace, OpenRouter, Ollama) |
| Video            | FFmpeg                                                         |
| Vision / OCR     | OpenCV + Tesseract (pytesseract)                                |
| Tests            | pytest + pytest-asyncio (backend), vitest (frontend)           |
| Tooling          | uv (Python), pnpm (Node), Docker Compose                       |


Vector database (Chroma) and LangGraph orchestration are planned but not
included in this slice.

---

## Repository layout

```
.
+- backend/                # FastAPI service + workers
|  +- app/
|  |  +- main.py
|  |  +- core/             # config, logging, security, errors
|  |  +- db/               # async engine, base, session
|  |  +- modules/          # auth, projects, assets, transcripts, generation, outputs
|  |  +- ai/               # llm/, whisper/, ffmpeg/, vision/
|  |  +- storage/          # MinIO client and signed URL helpers
|  |  +- workers/          # dramatiq broker + job modules
|  +- alembic/             # migrations
|  +- tests/               # pytest
|  +- pyproject.toml
|  +- .env.example
+- frontend/               # Vite + React + TS + Tailwind
|  +- src/
|  +- public/
|  +- package.json
|  +- .env.example
+- infrastructure/
|  +- docker-compose.yml
|  +- minio/init.sh
|  +- ollama/pull-models.sh
|  +- README.md
+- docs/
+- .env.example
+- .gitignore
+- README.md
```

---

## Prerequisites

You need only:

- **Docker Desktop** (or any OCI-compatible runtime with `docker compose`).
- **Node.js 20+** and **pnpm** (or npm).
- **Python 3.11+** and **uv** (or pip + venv).

Ollama, Postgres, MinIO, Redis, and MailHog all run via `docker compose`.
The LLM models are pulled on demand by `infrastructure/ollama/pull-models.sh`.

---

## Quick start (local dev)

```bash
# 1. Copy env files (never commit the real ones).
cp .env.example .env
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env

# 2. Start infrastructure (postgres, minio, redis, ollama, backend).
docker compose -f infrastructure/docker-compose.yml up -d

# 3. Pull a default LLM model into Ollama (optional, first run).
docker compose -f infrastructure/docker-compose.yml --profile ollama-pull run ollama-pull

# 4. Install backend dependencies and run migrations (local dev without Docker backend).
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port 5000

# 5. In another terminal, start a worker.
cd backend
uv run dramatiq app.workers.broker -p 1 -t 1

# 6. Install frontend dependencies and start the dev server.
cd frontend
pnpm install
pnpm dev
```

Open:

- Frontend:     http://localhost:5173
- API:          http://localhost:5000/docs
- MinIO:        http://localhost:9001 (login: `minioadmin` / `minioadmin`)
- MailHog:      http://localhost:8025
- Ollama:       http://localhost:11434

---

## Architectural rules (from `docs/archtecture.md`)

1. **Database is the source of truth.** Every output is traceable to a project,
   input asset, generation request, and AI model version.
2. **Business logic lives in services.** Routes are thin. AI logic lives in
   `app/ai/*` services. No AI in routes.
3. **All long-running work is async.** Dramatiq workers handle AI, FFmpeg,
   transcription, and OCR. Routes never block on AI.
4. **Storage is opaque.** Clients only ever see signed URLs.
5. **Modules are plug-in shaped.** A new studio is a new module folder plus a
   registration entry in the generation pipeline; no core rewrites.
6. **LLMs are abstracted.** Only Ollama is supported today, but the
   `LLMProvider` protocol makes it easy to add others later.

---

## License

TBD.
