#!/bin/sh
set -eu

echo "Running database migrations..."
alembic upgrade head

echo "Running idempotent seed..."
python -m app.services.seed

echo "Starting FastAPI server..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
