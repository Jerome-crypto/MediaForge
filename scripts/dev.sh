#!/usr/bin/env bash
# scripts/dev.sh - cross-platform dev helper (POSIX).
# Usage: scripts/dev.sh up|down|logs|ps|reset|backend|worker|frontend|test

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE_FILE="$ROOT_DIR/infrastructure/docker-compose.yml"

cmd="${1:-help}"
shift || true

require() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "error: '$1' is not installed or not on PATH" 1>&2
    exit 1
  fi
}

case "$cmd" in
  up)
    require docker
    (cd "$ROOT_DIR" && docker compose -f "$COMPOSE_FILE" up -d "$@")
    ;;
  down)
    require docker
    (cd "$ROOT_DIR" && docker compose -f "$COMPOSE_FILE" down "$@")
    ;;
  logs)
    require docker
    (cd "$ROOT_DIR" && docker compose -f "$COMPOSE_FILE" logs -f "$@")
    ;;
  ps)
    require docker
    (cd "$ROOT_DIR" && docker compose -f "$COMPOSE_FILE" ps)
    ;;
  reset)
    require docker
    (cd "$ROOT_DIR" && docker compose -f "$COMPOSE_FILE" down -v)
    ;;
  ollama)
    require docker
    (cd "$ROOT_DIR" && docker compose -f "$COMPOSE_FILE" --profile ollama-pull run ollama-pull)
    ;;
  backend)
    require uv
    (cd "$ROOT_DIR/backend" && uv run uvicorn app.main:app --reload --port 5000)
    ;;
  worker)
    require uv
    (cd "$ROOT_DIR/backend" && uv run dramatiq app.workers.broker -p 1 -t 1)
    ;;
  frontend)
    require pnpm
    (cd "$ROOT_DIR/frontend" && pnpm dev)
    ;;
  test)
    require uv
    (cd "$ROOT_DIR/backend" && uv run pytest -q)
    ;;
  help|*)
    cat <<EOF
MediaForge dev helper

  scripts/dev.sh up        Start core infra (postgres, minio, redis, mailhog)
  scripts/dev.sh down      Stop core infra
  scripts/dev.sh logs      Tail infra logs
  scripts/dev.sh ps        Show running infra containers
  scripts/dev.sh reset     Stop infra and delete volumes
  scripts/dev.sh ollama    Start Ollama and pull the default model
  scripts/dev.sh backend   Run the FastAPI dev server (uv)
  scripts/dev.sh worker    Run a Dramatiq worker (uv)
  scripts/dev.sh frontend  Run the Vite dev server (pnpm)
  scripts/dev.sh test      Run the backend test suite (pytest)
EOF
    ;;
esac