#!/usr/bin/env bash
# infrastructure/ollama/pull-models.sh
# Pull a model into the running Ollama container. Defaults to the project's
# MEDIAFORGE_OLLAMA_DEFAULT_MODEL. Pass one or more model names as args.

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

if [ -f "$ROOT_DIR/.env" ]; then
  # shellcheck disable=SC1091
  set -a; . "$ROOT_DIR/.env"; set +a
fi

MODELS=("$@")
if [ ${#MODELS[@]} -eq 0 ]; then
  MODELS=("${MEDIAFORGE_OLLAMA_DEFAULT_MODEL:-qwen3}")
fi

CONTAINER="${MEDIAFORGE_OLLAMA_CONTAINER:-mediaforge-ollama}"

if ! docker ps --format '{{.Names}}' | grep -q "^${CONTAINER}$"; then
  echo "ollama container '${CONTAINER}' is not running. Start it with:" >&2
  echo "  docker compose -f infrastructure/docker-compose.yml --profile ollama up -d" >&2
  exit 1
fi

for m in "${MODELS[@]}"; do
  echo "  pulling ${m} -> ${CONTAINER}"
  docker exec "$CONTAINER" ollama pull "$m"
done

docker exec "$CONTAINER" ollama list