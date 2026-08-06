#!/bin/sh
set -e

if [ "$RUN_MIGRATIONS" = "true" ]; then
    echo "Running database migrations..."
    for i in $(seq 1 30); do
        if alembic upgrade head; then
            echo "Database migrations completed successfully."
            break
        else
            echo "Migration attempt $i failed, retrying in 2 seconds..."
            sleep 2
        fi
    done
fi

exec "$@"
