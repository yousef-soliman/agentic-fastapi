#!/bin/bash
set -euo pipefail

echo "Starting agentic-fastapi..."

LOG_LEVEL="${LOG_LEVEL:-info}"

echo "Waiting for database at ${DB_HOST}:${DB_PORT}..."
for i in {1..120}; do
    if pg_isready -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" > /dev/null 2>&1; then
        echo "Database is ready!"
        break
    fi
    if [ $i -eq 120 ]; then
        echo "Database not ready after 120s. Exiting."
        exit 1
    fi
    echo "Database not ready, waiting... ($i/120)"
    sleep 2
done

echo "Running Alembic migrations..."
alembic upgrade head
echo "Migrations completed successfully!"

WORKERS="${GUNICORN_WORKERS:-1}"
echo "Starting FastAPI application with Uvicorn (workers=${WORKERS})..."
exec uvicorn main:app \
    --host 0.0.0.0 \
    --port 8000 \
    --workers "$WORKERS" \
    --forwarded-allow-ips "*" \
    --log-level "$LOG_LEVEL"
