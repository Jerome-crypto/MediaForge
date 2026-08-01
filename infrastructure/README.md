# infrastructure/README.md

# MediaForge infrastructure

This directory contains the runtime services for local development and
single-host deployments. Everything here is plain Docker Compose so an NGO
can host MediaForge on a small VPS (Hetzner, Contabo, OVH, DigitalOcean)
with no per-request AI cost.

## Profiles

- `core`   - postgres, minio, redis, mailhog, minio-init (always-on)
- `ollama` - opt-in LLM runtime; not started by default

```bash
# Core infra only (api + workers can run as host processes for dev):
docker compose -f infrastructure/docker-compose.yml --profile core up -d

# Add Ollama for local LLM inference:
docker compose -f infrastructure/docker-compose.yml --profile ollama up -d

# Both profiles:
docker compose -f infrastructure/docker-compose.yml --profile core --profile ollama up -d
```

## Services

| Service      | Port  | Notes                                                |
| ------------ | ----- | ---------------------------------------------------- |
| postgres     | 5432  | `mediaforge` database, persistent volume `pg-data`   |
| minio        | 9000  | S3 API, persistent volume `minio-data`              |
| minio (ui)   | 9001  | MinIO console (login: `minioadmin` / `minioadmin`)   |
| redis        | 6379  | Persistent volume `redis-data`                       |
| mailhog      | 1025  | SMTP catcher                                         |
| mailhog (ui) | 8025  | Web UI for sent mail                                 |
| ollama       | 11434 | LLM runtime, persistent volume `ollama-data`         |

The `minio-init` service runs once on first boot and creates the buckets
listed in the architecture doc: `uploads`, `transcripts`, `outputs`,
`exports`, `voices`, `templates`. Buckets are private; clients receive
signed URLs only.

## Pulling LLM models

```bash
# Default model (qwen3):
infrastructure/ollama/pull-models.sh

# Or pick another:
infrastructure/ollama/pull-models.sh qwen2.5 llama3 deepseek-r1 mistral
```

Supported model families are enumerated in `backend/app/ai/llm/registry.py`.

## GPU on Linux / WSL2

Uncomment the `deploy.resources` block under `ollama:` in
`docker-compose.yml` and install the NVIDIA Container Toolkit. Restart the
stack with `--profile ollama up -d`. Models will load into VRAM instead of
RAM.

## Resetting local data

```bash
docker compose -f infrastructure/docker-compose.yml --profile core down -v
```

This removes the named volumes (Postgres, MinIO, Redis, Ollama).