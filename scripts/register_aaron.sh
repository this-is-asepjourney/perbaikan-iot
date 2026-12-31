#!/usr/bin/env bash
set -euo pipefail

# Registrasi otomatis perbaikan-iot ke Aaron Core v3.5 (Homelab Server)
# Usage:
#   AARON_OWNER_KEY=<MASTER_OWNER_KEY> ./scripts/register_aaron.sh
# Opsional:
#   AARON_CORE_URL=http://192.168.25.105:8090
#   ENABLE_DEFAULT_RULES=true
#   ENABLE_CF_ROUTE=false

SERVER_LAN_IP="${SERVER_LAN_IP:-192.168.25.105}"
APP_PORT="${APP_PORT:-3106}"
AARON_CORE_URL="${AARON_CORE_URL:-http://${SERVER_LAN_IP}:8090}"
AARON_OWNER_KEY="${AARON_OWNER_KEY:-}"
ENABLE_DEFAULT_RULES="${ENABLE_DEFAULT_RULES:-true}"
ENABLE_CF_ROUTE="${ENABLE_CF_ROUTE:-false}"

if [ -z "${AARON_OWNER_KEY}" ]; then
  echo "Error: Set AARON_OWNER_KEY environment variable first." >&2
  exit 1
fi

echo "[1/6] Membuat database PostgreSQL 'perbaikan_iot' lewat Aaron Core..."
curl -sS -X POST "${AARON_CORE_URL}/api/databases/create" \
  -H "X-Aaron-Key: ${AARON_OWNER_KEY}" \
  -H "Content-Type: application/json" \
  -d '{"engine":"postgresql","database_name":"perbaikan_iot"}' || true
echo ""

echo "[2/6] Mendaftarkan workspace project 'perbaikan-iot'..."
curl -sS -X POST "${AARON_CORE_URL}/api/projects" \
  -H "X-Aaron-Key: ${AARON_OWNER_KEY}" \
  -H "Content-Type: application/json" \
  -d '{
    "slug": "perbaikan-iot",
    "name": "Perbaikan IoT",
    "description": "Manajemen tiket perbaikan, histori teknisi & maintenance preventif perangkat IoT",
    "status": "active",
    "local_domain": "perbaikan-iot.homelab",
    "public_domain": "repair.homelabfa.online",
    "db_name": "perbaikan_iot",
    "minio_bucket": "images",
    "mqtt_prefix": "aaron/perbaikan-iot/#",
    "service_slugs": ["perbaikan-iot", "postgres", "mosquitto", "minio"]
  }' || true
echo ""

echo "[3/6] Menerbitkan Scoped API Key (role: developer)..."
KEY_RESPONSE="$(curl -sS -X POST "${AARON_CORE_URL}/api/api-keys" \
  -H "X-Aaron-Key: ${AARON_OWNER_KEY}" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "perbaikan-iot-backend",
    "project_slug": "perbaikan-iot",
    "role": "developer"
  }')"
echo "Response API Key (simpan ke .env sebagai AARON_API_KEY):"
echo "${KEY_RESPONSE}"
echo ""

echo "[4/6] Mendaftarkan service 'perbaikan-iot' ke Service Registry..."
curl -sS -X POST "${AARON_CORE_URL}/api/services" \
  -H "X-Aaron-Key: ${AARON_OWNER_KEY}" \
  -H "Content-Type: application/json" \
  -d "{
    \"slug\": \"perbaikan-iot\",
    \"name\": \"Perbaikan IoT\",
    \"category\": \"web-app\",
    \"description\": \"Sistem tiket perbaikan & maintenance perangkat IoT\",
    \"internal_url\": \"http://perbaikan-iot:${APP_PORT}\",
    \"local_domain\": \"perbaikan-iot.homelab\",
    \"public_domain\": \"repair.homelabfa.online\",
    \"port\": ${APP_PORT},
    \"protocol\": \"http\",
    \"health_endpoint\": \"http://perbaikan-iot:${APP_PORT}/api/health\",
    \"container_name\": \"perbaikan-iot\",
    \"managed_by\": \"docker-compose\"
  }" || true
echo ""

echo "[5/6] Sinkronisasi Nginx vhost lokal (*.homelab)..."
curl -sS -X POST "${AARON_CORE_URL}/api/routing/sync/perbaikan-iot" \
  -H "X-Aaron-Key: ${AARON_OWNER_KEY}" || true
echo ""

if [ "${ENABLE_CF_ROUTE}" = "true" ]; then
  echo "[5b] Menambahkan rute Cloudflare Tunnel (repair.homelabfa.online)..."
  curl -sS -X POST "${AARON_CORE_URL}/api/dns/routes" \
    -H "X-Aaron-Key: ${AARON_OWNER_KEY}" \
    -H "Content-Type: application/json" \
    -d "{\"subdomain\":\"repair\",\"service\":\"http://host.docker.internal:${APP_PORT}\",\"note\":\"Perbaikan IoT\"}" || true
  echo ""
fi

if [ "${ENABLE_DEFAULT_RULES}" = "true" ]; then
  echo "[6/6] Membuat aturan Aaron Brain default (Eternal Offline & Overheat >35C)..."
  curl -sS -X POST "${AARON_CORE_URL}/api/rules" \
    -H "X-Aaron-Key: ${AARON_OWNER_KEY}" \
    -H "Content-Type: application/json" \
    -d "{
      \"name\": \"Auto-Tiket Eternal Offline\",
      \"trigger_type\": \"mqtt\",
      \"source_group\": \"eternal\",
      \"topic_contains\": \"/SysCtrl\",
      \"field_name\": \"STS\",
      \"operator\": \"==\",
      \"threshold\": \"OFF\",
      \"action_notify\": true,
      \"action_webhook_url\": \"http://127.0.0.1:8090/perbaikan-iot/api/webhooks/aaron\",
      \"cooldown_sec\": 900,
      \"quiet_hours\": \"23:00-06:00\",
      \"is_enabled\": true
    }" || true
  echo ""

  curl -sS -X POST "${AARON_CORE_URL}/api/rules" \
    -H "X-Aaron-Key: ${AARON_OWNER_KEY}" \
    -H "Content-Type: application/json" \
    -d "{
      \"name\": \"Auto-Tiket Eternal Overheat (>35C)\",
      \"trigger_type\": \"mqtt\",
      \"source_group\": \"eternal\",
      \"topic_contains\": \"/Eternal/suhu\",
      \"field_name\": \"suhu\",
      \"operator\": \">\",
      \"threshold\": \"35\",
      \"action_notify\": true,
      \"action_webhook_url\": \"http://127.0.0.1:8090/perbaikan-iot/api/webhooks/aaron\",
      \"cooldown_sec\": 1800,
      \"is_enabled\": true
    }" || true
  echo ""
fi

echo "Registrasi selesai! Masukkan nilai AARON_API_KEY ke .env lalu jalankan: docker compose up -d --build"
