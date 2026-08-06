#!/bin/sh
set -e

if [ "$RUN_MIGRATIONS" = "true" ]; then
    echo "Running database migrations..."
    MIGRATED=0
    for i in $(seq 1 30); do
        if alembic upgrade head; then
            echo "Database migrations completed successfully."
            MIGRATED=1
            break
        else
            echo "Migration attempt $i failed, retrying in 2 seconds..."
            sleep 2
        fi
    done
    if [ "$MIGRATED" -ne 1 ]; then
        echo "ERROR: Database migrations failed after 30 attempts."
        exit 1
    fi
fi

exec "$@"
