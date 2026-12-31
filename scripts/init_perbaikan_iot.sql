-- Skema SQL Idempoten untuk Database PostgreSQL 16: perbaikan_iot
-- Referensi: INTEGRASI_PERBAIKAN_IOT.md (Bagian 3.2)
-- Jalankan pada database `perbaikan_iot` (mis. psql -U fadb -d perbaikan_iot -f scripts/init_perbaikan_iot.sql)

-- 1. Tiket Perbaikan Perangkat IoT
CREATE TABLE IF NOT EXISTS iot_repair_tickets (
    id BIGSERIAL PRIMARY KEY,
    ticket_code VARCHAR(32) NOT NULL UNIQUE,       -- mis. RPR-20261231-001
    device_serial VARCHAR(64) NOT NULL,            -- mis. ETL-ESP32-001 (merujuk MCID)
    source_group VARCHAR(32) NOT NULL DEFAULT 'eternal', -- eternal, pt, sysctrl, manual
    source_rule VARCHAR(120) DEFAULT '',           -- nama aaron_rules pemicu jika auto-tiket
    severity VARCHAR(16) NOT NULL DEFAULT 'medium',-- low, medium, high, critical
    status VARCHAR(24) NOT NULL DEFAULT 'open',    -- open, in_progress, waiting_part, resolved, closed
    title VARCHAR(180) NOT NULL,
    description TEXT DEFAULT '',
    diagnosis TEXT DEFAULT '',
    resolution TEXT DEFAULT '',
    assigned_to VARCHAR(80) DEFAULT '',
    reported_by VARCHAR(80) DEFAULT 'aaron-brain',
    evidence_urls JSONB DEFAULT '[]'::jsonb,       -- link / object key MinIO via Aaron
    metadata JSONB DEFAULT '{}'::jsonb,            -- snapshot suhu/rssi/disconnect_reason saat kejadian
    opened_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP WITH TIME ZONE DEFAULT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 2. Kronologi / Log Tindakan Teknisi & Perubahan Status
CREATE TABLE IF NOT EXISTS iot_repair_logs (
    id BIGSERIAL PRIMARY KEY,
    ticket_id BIGINT NOT NULL REFERENCES iot_repair_tickets(id) ON DELETE CASCADE,
    actor VARCHAR(80) NOT NULL DEFAULT 'system',
    action_type VARCHAR(32) NOT NULL DEFAULT 'note', -- created, status_change, note, part_replaced, photo_added
    old_status VARCHAR(24) DEFAULT '',
    new_status VARCHAR(24) DEFAULT '',
    message TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 3. Jadwal Maintenance Preventif Perangkat
CREATE TABLE IF NOT EXISTS iot_device_maintenance (
    id SERIAL PRIMARY KEY,
    device_serial VARCHAR(64) NOT NULL,
    task_name VARCHAR(140) NOT NULL,
    interval_days INT NOT NULL DEFAULT 30,
    last_done_at TIMESTAMP WITH TIME ZONE DEFAULT NULL,
    next_due_at TIMESTAMP WITH TIME ZONE NOT NULL,
    assigned_to VARCHAR(80) DEFAULT '',
    status VARCHAR(24) NOT NULL DEFAULT 'scheduled', -- scheduled, due, overdue, paused
    notes TEXT DEFAULT '',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Indexes untuk query cepat dan deduplikasi auto-tiket
CREATE INDEX IF NOT EXISTS idx_repair_tickets_device_status
    ON iot_repair_tickets (device_serial, status);
CREATE INDEX IF NOT EXISTS idx_repair_tickets_opened_at
    ON iot_repair_tickets (opened_at DESC);
CREATE INDEX IF NOT EXISTS idx_repair_logs_ticket_time
    ON iot_repair_logs (ticket_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_maintenance_due
    ON iot_device_maintenance (status, next_due_at);

GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO fadb;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO fadb;
