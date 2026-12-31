#!/bin/sh
set -eu

API_PORT="${API_PORT:-8106}"

echo "Running database migrations..."
alembic upgrade head

echo "Running idempotent seed..."
python -m perbaikan_iot.services.seed

echo "Starting FastAPI server on port ${API_PORT}..."
exec uvicorn perbaikan_iot.main:app --host 0.0.0.0 --port "${API_PORT}"
