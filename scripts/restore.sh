#!/usr/bin/env bash
set -euo pipefail

# Restore PostgreSQL database and repair_photos Docker volume from a backup directory.
# Usage: ./scripts/restore.sh <path_to_backup_dir>

if [ "$#" -lt 1 ]; then
  echo "Usage: $0 <backup_dir>" >&2
  exit 1
fi

BACKUP_DIR="$(cd "$1" && pwd)"

if [ ! -f "${BACKUP_DIR}/db.sql.gz" ] || [ ! -f "${BACKUP_DIR}/repair_photos.tar.gz" ]; then
  echo "Error: Backup directory must contain db.sql.gz and repair_photos.tar.gz" >&2
  exit 1
fi

if [ -f "${BACKUP_DIR}/manifest.txt" ]; then
  echo "[1/4] Verifying SHA-256 checksums..."
  (
    cd "${BACKUP_DIR}"
    grep -E '^[0-9a-f]{64} ' manifest.txt | sha256sum -c -
  )
else
  echo "[1/4] No manifest.txt found; skipping checksum verification."
fi

PROJECT_NAME="$(docker compose config --format json 2>/dev/null | python3 -c 'import sys,json; print(json.load(sys.stdin).get("name",""))' 2>/dev/null || true)"
VOLUME_NAME="${PHOTOS_VOLUME:-}"
if [ -z "${VOLUME_NAME}" ]; then
  if [ -n "${PROJECT_NAME}" ]; then
    VOLUME_NAME="${PROJECT_NAME}_repair_photos"
  else
    VOLUME_NAME="$(basename "$(pwd)")_repair_photos"
  fi
fi

echo "[2/4] Restoring PostgreSQL database..."
gunzip -c "${BACKUP_DIR}/db.sql.gz" | docker compose exec -T db psql -U iot_repair -d iot_repair

echo "[3/4] Restoring repair photos volume (${VOLUME_NAME})..."
docker run --rm \
  -v "${VOLUME_NAME}:/target" \
  -v "${BACKUP_DIR}:/backup:ro" \
  alpine:3.20 \
  sh -c "rm -rf /target/* && tar xzf /backup/repair_photos.tar.gz -C /target"

echo "[4/4] Restarting backend service..."
docker compose restart backend

echo "Restore complete."
echo "Next steps: Verify GET /health, login, confirm device/repair counts, and open a sample repair photo."
