#!/usr/bin/env bash
# infrastructure/minio/init.sh
# Standalone helper to create the MediaForge buckets when not using the
# minio-init service inside docker-compose. Uses mc (MinIO client) and the
# values from the project's root .env.

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

if [ -f "$ROOT_DIR/.env" ]; then
  # shellcheck disable=SC1091
  set -a; . "$ROOT_DIR/.env"; set +a
fi

BUCKETS=(uploads transcripts outputs exports voices templates)

ENDPOINT="http://${MEDIAFORGE_MINIO_ENDPOINT:-localhost:9000}"
ACCESS_KEY="${MEDIAFORGE_MINIO_ACCESS_KEY:-minioadmin}"
SECRET_KEY="${MEDIAFORGE_MINIO_SECRET_KEY:-minioadmin}"

if ! command -v mc >/dev/null 2>&1; then
  echo "mc (MinIO client) is required: https://min.io/docs/minio/linux/reference/minio-mc.html" >&2
  exit 1
fi

mc alias set mediaforge "$ENDPOINT" "$ACCESS_KEY" "$SECRET_KEY"

for b in "${BUCKETS[@]}"; do
  mc mb --ignore-existing "mediaforge/$b"
  mc anonymous set none "mediaforge/$b" >/dev/null
  echo "  bucket ready: $b"
done

echo "minio: ${#BUCKETS[@]} buckets ensured at $ENDPOINT"