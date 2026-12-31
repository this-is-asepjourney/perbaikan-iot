# IoT Device Repair Management System

A full-stack web application for recording, tracking, and reporting repairs of factory IoT devices, implemented from `iot-device-repair-management-blueprint.md` (v1.0).

**Core principle:** *One device has one unique identity (MCID and/or MAC Address) and can have multiple historical repair records.*

## Architecture & Repository Layout

```text
perbaikan-iot/
├── frontend/                   # Next.js 14 (TypeScript, Tailwind CSS, @zxing/browser)
│   ├── app/                    # All 13 App Router routes (/login, /dashboard, /devices, /repairs, /reports, /factories, /users, /settings)
│   ├── components/             # Reusable scanner, device, repair, photo, dashboard, and shell components
│   ├── lib/                    # API client, AuthContext, QR/barcode payload parser, types, constants
│   └── Dockerfile              # Multi-stage standalone production build
├── backend/                    # FastAPI REST API (SQLAlchemy 2.0, Alembic, PostgreSQL/SQLite, Argon2, JWT)
│   ├── app/
│   │   ├── api/v1/             # Versioned REST endpoints (/api/v1/...)
│   │   ├── core/               # Config, DB engine, Argon2/JWT security, Pillow photo storage validation
│   │   ├── models/             # 8 ORM tables (factories, lines, devices, repairs, repair_photos, users, activity_logs, system_settings)
│   │   ├── repositories/       # Data-access layer
│   │   ├── schemas/            # Pydantic v2 request/response schemas & MCID/MAC normalization
│   │   ├── services/           # Business logic, RBAC policies, dashboard, Excel/CSV exports, idempotent seed
│   │   └── main.py
│   ├── migrations/             # Alembic schema migrations
│   ├── tests/                  # Automated pytest suite including all Blueprint Section 17 acceptance criteria
│   ├── requirements.txt
│   └── Dockerfile
├── scripts/
│   ├── backup.sh               # Paired PostgreSQL + repair_photos volume backup with SHA-256 manifest
│   └── restore.sh              # Checksum-verified restore script
├── storage/repair-photos/      # Local photo storage placeholder (mounted as Docker volume in production)
├── docker-compose.yml          # frontend (8085:3000) + backend (8000 internal) + postgres:17-alpine (internal)
└── .env.example
```

## Homelab × Aaron Core v3.5 Integration

Proyek ini telah terintegrasi penuh dengan infrastruktur homelab sesuai [INTEGRASI_PERBAIKAN_IOT.md](INTEGRASI_PERBAIKAN_IOT.md):

- **PostgreSQL 16 bersama** (`postgres:5432`, DB: `perbaikan_iot`): SQLAlchemy pool dibatasi maksimal `PG_POOL_MAX=5` (aman untuk shared `max_connections=60`). URL `postgresql://...` otomatis dinormalisasi ke `postgresql+psycopg://...`, atau dirakit otomatis dari `PG_HOST`, `PG_PORT`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, dan `PG_DB`.
- **Alokasi Port Homelab (bebas bentrok):**
  - `perbaikan-iot` (Next.js Web + Proxy): **`3106`** (menghindari `3001` Uptime Kuma & `3005` PSM Web)
  - `perbaikan-iot-api` (FastAPI Backend internal): **`8106`** (menghindari `8000` PAP API, `8001` PSM API, & `8090` Aaron Core)
  - Layanan bersama: `postgres:5432`, `aaron-core:8090`, `mosquitto:1883`, `minio:9000` (console `9002`)
- **Docker Compose Homelab** (`docker-compose.yml`): berjalan di jaringan eksternal `homelab`, port `3106:3106`, `mem_limit: 192m`, `NODE_OPTIONS=--max-old-space-size=144`, dan label Auto-Discovery Aaron Blueprint Flow (`aaron.layer: "apps"`, `aaron.connects_to: "postgres:sql,aaron-core:http,mosquitto:mqtt,minio:s3"`).
  - Untuk deployment standalone (dengan container PostgreSQL sendiri), gunakan `docker compose -f docker-compose.standalone.yml up -d --build`.
- **Aaron Core v3.5 API Client** (`backend/app/services/aaron_client.py`): autentikasi via header `X-Aaron-Key` (Scoped API Key role `developer`):
  - `POST /api/webhooks/aaron` — menerima auto-tiket dari `aaron_rules` (verifikasi `X-Webhook-Secret`, deduplikasi tiket terbuka per `(device_serial, source_rule)`, auto-link `devices.mcid`, dan publish balik ke `aaron/perbaikan-iot/<MCID>/ticket_created`).
  - Upload bukti foto ke **MinIO** via `POST /api/storage/upload` (`PHOTO_STORAGE_MODE=auto|aaron|local`).
  - Endpoint proxy di `/api/v1/aaron/*`: status & Server Pulse (`/api/relay/server-pulse`), ringkasan live Eternal ESP32 & PT Industrial, log MQTT diagnostik, test ingest MQTT, dan backup streaming PostgreSQL (`Admin` only).
- **Tabel Homelab Baru** (migrasi Alembic `0002_homelab_aaron_integration` & SQL idempoten [scripts/init_perbaikan_iot.sql](scripts/init_perbaikan_iot.sql)): `iot_repair_tickets`, `iot_repair_logs`, `iot_device_maintenance`, serta kolom metadata MinIO pada `repair_photos`.
- **Halaman Frontend Baru**: `/tickets`, `/tickets/[id]`, `/maintenance`, dan `/homelab`.

### Registrasi ke Aaron Core & Deploy Homelab
```bash
# 1. Buat DB, workspace project, scoped API key, service registry, Nginx sync & default rules
AARON_OWNER_KEY=<MASTER_OWNER_KEY> ./scripts/register_aaron.sh

# 2. Salin & sesuaikan .env (isi PG_PASSWORD, DATABASE_URL, AARON_API_KEY, WEBHOOK_SECRET, SECRET_KEY)
cp .env.example .env

# 3. Build & jalankan pada jaringan homelab (port 3106)
docker compose up -d --build
```

## Quick Start (Ubuntu / Docker Compose)

1. Copy the environment template and set strong secrets:
   ```bash
   cp .env.example .env
   # Edit .env: set DB_PASSWORD, DATABASE_URL (matching DB_PASSWORD), SECRET_KEY, and DEFAULT_ADMIN_PASSWORD
   ```
   To preload the sample data from Blueprint Section 7.3/7.4 (`Factory A`, `Factory B`, `MCID001`–`MCID003`, sample repairs, and a demo `technician` account), set `SEED_SAMPLE_DATA=true`.

2. Build and start the stack:
   ```bash
   docker compose up -d --build
   ```
   On startup, the backend container automatically runs `alembic upgrade head` and `python -m app.services.seed`.

3. Open the application:
   - Web UI: `http://<server-ip>:8085`
   - Backend health check (internal or proxied): `GET /health`
   - OpenAPI docs (when routed): `/api/v1/docs`

4. **Production HTTPS:** Place the app behind a reverse proxy (Caddy/Nginx) or Cloudflare Tunnel. Mobile browser camera scanning requires HTTPS (or `localhost`).

5. **Default Admin Account:** Created on first startup from `DEFAULT_ADMIN_USERNAME` (default `admin`) and `DEFAULT_ADMIN_PASSWORD` (default `ChangeMe123!`). Change this password immediately before pilot use.

> PostgreSQL is intentionally NOT exposed on a public host port in `docker-compose.yml`.

## Local Development & Backend Testing

### Backend (Python 3.11+)
```powershell
python -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt

# Run Alembic migration check against a local SQLite database
$env:DATABASE_URL="sqlite:///./dev.db"
Push-Location backend
..\backend\.venv\Scripts\alembic.exe upgrade head
..\backend\.venv\Scripts\python.exe -m app.services.seed
..\backend\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8106
Pop-Location
```

### Run Automated Tests
```powershell
Push-Location backend
.\.venv\Scripts\pytest.exe -v
Pop-Location
```
The suite covers authentication, Argon2/JWT, RBAC, factory/line validation, MCID/MAC normalization & uniqueness (including NULL exception), identity-change audit logs, multi-repair history preservation, location-update validation, soft cancellation, Pillow image content validation & protected downloads, dashboard aggregations, Excel/CSV exports (all 12 Blueprint Section 15 columns), and all 12 Blueprint Section 17 acceptance criteria.

### Frontend (Node 20+)
```bash
cd frontend
npm install
npm run dev     # proxies /api/v1/* to BACKEND_INTERNAL_URL (default http://localhost:8106)
# or production build:
npm run build && npm run start
```

## QR & Barcode Payload Format

The browser scanner (`@zxing/browser`) supports QR codes and common 1D barcodes with:
- Key-value payload (Blueprint Section 9):
  ```text
  MCID=MCID001
  MAC=AA:BB:CC:11:22:33
  ```
- JSON payload: `{"mcid":"MCID001","mac_address":"AA:BB:CC:11:22:33"}`
- Raw MAC address or raw MCID / 1D barcode string

Duplicate scans within 3 seconds are automatically ignored. If camera access is unavailable or denied, technicians can enter MCID or MAC manually.

## Security Highlights

- **Passwords:** Argon2 (`argon2-cffi`).
- **Authentication:** Bearer JWT (`PyJWT`), expiration configurable via `ACCESS_TOKEN_EXPIRE_MINUTES`.
- **Authorization:** Role-based (`admin` vs `technician`). Technician identity on repairs is always derived from the authenticated token.
- **Photo Uploads:** `multipart/form-data`, verified via Pillow (`Image.verify()` — never trusts extension/MIME alone), size-limited, saved with server-generated UUID filenames under safe path containment, served only through authenticated `GET /api/v1/repairs/{repair_id}/photos/{photo_id}` with `X-Content-Type-Options: nosniff`.
- **Soft Cancellation:** Repair records are never permanently deleted. Admins cancel records with a required reason, preserving audit history.
- **Audit Trail:** Activity logs track logins, device registrations, device identity changes, relocations, repair creation, status changes, photo uploads, cancellations, user management, and policy changes.

## Backup & Restore

Always back up PostgreSQL and the `repair_photos` Docker volume together:

```bash
chmod +x scripts/backup.sh scripts/restore.sh

# Create backup in ./backups/<UTC_TIMESTAMP>/
./scripts/backup.sh

# Restore from a backup directory (verifies SHA-256 manifest first)
./scripts/restore.sh ./backups/<UTC_TIMESTAMP>
```

Test restoration periodically on a staging host: verify `GET /health`, log in, confirm device/repair counts match, and open a sample before/after repair photo.
#   p e r b a i k a n - i o t 
 
 