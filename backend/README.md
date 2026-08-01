# MediaForge Backend

FastAPI service plus Dramatiq workers. See the root `README.md` for the
full stack and `docs/archtecture.md` for the rules this module follows.

## Layout

```
app/
  main.py                # app factory, CORS, logging, /health, /metrics, /docs
  core/
    config.py            # pydantic-settings
    logging.py           # structlog + JSON formatter
    security.py          # argon2 + JWT helpers
    errors.py            # exception handlers
  db/
    session.py           # async engine, session dependency
    base.py              # DeclarativeBase
  modules/
    auth/                # register, login, refresh, reset
    projects/            # projects CRUD
    assets/              # uploads, metadata, signed URLs
    transcripts/         # whisper-backed transcripts
    generation/          # AI jobs (orchestrated by workers/)
    outputs/             # generated artefacts registry
  ai/
    llm/                 # LLMProvider protocol + Ollama + registry
    whisper/             # faster-whisper service
    ffmpeg/              # audio/video primitives
    vision/              # OpenCV + Tesseract OCR
  storage/
    minio.py             # signed-URL helpers
  workers/
    broker.py            # dramatiq broker (redis)
    jobs/                # transcription, generation, etc.
alembic/                 # migrations
tests/                   # pytest
```

## Local dev

```bash
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port 5000
# In another terminal:
uv run dramatiq app.workers.broker -p 1 -t 1
```

The `scripts/dev.ps1` (or `scripts/dev.sh`) wrappers at the repo root do
the same thing with the right working directory.