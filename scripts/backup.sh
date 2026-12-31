#!/usr/bin/env bash
set -euo pipefail

# Backup PostgreSQL database and repair_photos Docker volume together.
# Usage: ./scripts/backup.sh [backup_root_dir]

BACKUP_ROOT="${1:-./backups}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
TARGET_DIR="${BACKUP_ROOT}/${TIMESTAMP}"
PROJECT_NAME="$(docker compose config --format json 2>/dev/null | python3 -c 'import sys,json; print(json.load(sys.stdin).get("name",""))' 2>/dev/null || true)"
VOLUME_NAME="${PHOTOS_VOLUME:-}"

if [ -z "${VOLUME_NAME}" ]; then
  if [ -n "${PROJECT_NAME}" ]; then
    VOLUME_NAME="${PROJECT_NAME}_repair_photos"
  else
    VOLUME_NAME="$(basename "$(pwd)")_repair_photos"
  fi
fi

mkdir -p "${TARGET_DIR}"

echo "[1/3] Dumping PostgreSQL database..."
docker compose exec -T db pg_dump -U iot_repair -d iot_repair --clean --if-exists | gzip > "${TARGET_DIR}/db.sql.gz"

echo "[2/3] Archiving repair photos volume (${VOLUME_NAME})..."
docker run --rm \
  -v "${VOLUME_NAME}:/source:ro" \
  -v "$(cd "${TARGET_DIR}" && pwd):/backup" \
  alpine:3.20 \
  tar czf /backup/repair_photos.tar.gz -C /source .

echo "[3/3] Writing checksum manifest..."
(
  cd "${TARGET_DIR}"
  echo "timestamp=${TIMESTAMP}" > manifest.txt
  echo "volume=${VOLUME_NAME}" >> manifest.txt
  sha256sum db.sql.gz repair_photos.tar.gz >> manifest.txt
)

echo "Backup complete: ${TARGET_DIR}"
ls -lh "${TARGET_DIR}"
