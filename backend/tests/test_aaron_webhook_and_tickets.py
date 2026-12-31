from typing import Any

from fastapi.testclient import TestClient

from perbaikan_iot.core.config import Settings, settings
from tests.conftest import make_image_bytes


class FakeAaronClient:
    def __init__(self) -> None:
        self.published: list[tuple[str, dict[str, Any]]] = []
        self.ingested: list[tuple[str, dict[str, Any]]] = []
        self.uploads: list[tuple[str, str, str]] = []
        self.backups: list[tuple[str, str]] = []

    def is_configured(self) -> bool:
        return True

    @property
    def base_url(self) -> str:
        return "http://aaron-core:8090"

    def build_event_topic(self, device_serial: str, event: str) -> str:
        return f"aaron/perbaikan-iot/{device_serial.strip().upper()}/{event}"

    def publish_mqtt(self, topic: str, payload: dict[str, Any], **_kwargs: Any) -> dict[str, Any]:
        self.published.append((topic, payload))
        return {"ok": True, "topic": topic}

    def ingest_mqtt(self, topic: str, payload: dict[str, Any], **_kwargs: Any) -> dict[str, Any]:
        self.ingested.append((topic, payload))
        return {"ok": True, "topic": topic}

    def upload_storage(
        self,
        *,
        bucket: str,
        filename: str,
        content: bytes,
        content_type: str,
    ) -> dict[str, Any]:
        self.uploads.append((bucket, filename, content_type))
        return {
            "bucket": bucket,
            "object_key": f"repairs/{filename}",
            "url": f"http://minio:9000/{bucket}/repairs/{filename}",
            "size": len(content),
        }

    def get_server_pulse(self) -> dict[str, Any]:
        return {"cpu_pct": 12.5, "mem_used_mb": 1420, "mem_total_mb": 3276, "status": "healthy"}

    def get_eternal_summary(self) -> dict[str, Any]:
        return {"devices": [{"mcid": "ETL-ESP32-001", "status": "online", "suhu": 29.4, "rssi": -61}]}

    def get_pt_summary(self) -> dict[str, Any]:
        return {"machines": [{"name": "Mesin-01", "status": "online"}]}

    def get_mqtt_logs(self, **_kwargs: Any) -> list[dict[str, Any]]:
        return [{"topic": "/Eternal/suhu", "payload": {"MCID": "ETL-ESP32-001", "suhu": 36.2}}]

    def get_mqtt_live(self, **_kwargs: Any) -> list[dict[str, Any]]:
        return [{"topic": "aaron/perbaikan-iot/ETL-ESP32-001/ticket_created", "payload": {"event": "ticket_created"}}]

    def trigger_database_backup(
        self, *, database_name: str = "perbaikan_iot", engine: str = "postgresql"
    ) -> dict[str, Any]:
        self.backups.append((database_name, engine))
        return {"ok": True, "bucket": "backups", "object": f"{database_name}.sql.gz"}


def test_api_health_endpoint(client: TestClient) -> None:
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["ok"] is True
    assert body["service"] == "perbaikan-iot"
    assert body["database"] == "ok"


def test_aaron_webhook_secret_dedup_and_publish(
    client: TestClient,
    tech_headers: dict[str, str],
    factory_and_lines: dict,
    monkeypatch,
) -> None:
    fake = FakeAaronClient()
    monkeypatch.setattr(settings, "WEBHOOK_SECRET", "top-secret-webhook")
    monkeypatch.setattr("perbaikan_iot.services.ticket_service.get_aaron_client", lambda: fake)

    # Register matching device so auto-link works
    fa = factory_and_lines["factory_a"]
    l1 = factory_and_lines["fa_line_1"]
    dev = client.post(
        "/api/v1/devices",
        json={"mcid": "ETL-ESP32-001", "mac_address": "AA:11:22:33:44:55", "factory_id": fa["id"], "line_id": l1["id"]},
        headers=tech_headers,
    ).json()

    payload = {
        "device_id": "ETL-ESP32-001",
        "rule_name": "Auto-Tiket Eternal Overheat (>35C)",
        "source_group": "eternal",
        "severity": "high",
        "message": "Suhu mencapai 37.5C",
    }

    # Wrong/missing secret rejected
    bad = client.post("/api/webhooks/aaron", json=payload)
    assert bad.status_code == 401

    # Valid secret creates auto-ticket & publishes MQTT event
    ok1 = client.post(
        "/api/webhooks/aaron",
        json=payload,
        headers={"X-Webhook-Secret": "top-secret-webhook"},
    )
    assert ok1.status_code == 200
    t1 = ok1.json()
    assert t1["ok"] is True
    assert t1["deduplicated"] is False
    assert t1["device_serial"] == "ETL-ESP32-001"
    assert len(fake.published) == 1
    assert fake.published[0][0] == "aaron/perbaikan-iot/ETL-ESP32-001/ticket_created"

    # Linked device ID verified
    detail = client.get(f"/api/v1/tickets/{t1['ticket_id']}", headers=tech_headers).json()
    assert detail["device_id"] == dev["id"]
    assert detail["reported_by"] == "aaron-brain"
    assert len(detail["logs"]) == 1

    # Repeated alert while open is deduplicated
    ok2 = client.post(
        "/api/webhooks/aaron",
        json=payload,
        headers={"X-Webhook-Secret": "top-secret-webhook"},
    )
    assert ok2.status_code == 200
    assert ok2.json()["deduplicated"] is True
    assert ok2.json()["ticket_code"] == t1["ticket_code"]
    assert len(fake.published) == 1  # No duplicate MQTT publish

    # Resolve ticket -> publishes ticket_resolved
    upd = client.patch(
        f"/api/v1/tickets/{t1['ticket_id']}",
        json={"status": "resolved", "resolution": "Replaced fan and DHT11 module"},
        headers=tech_headers,
    )
    assert upd.status_code == 200
    assert upd.json()["resolved_at"] is not None
    assert fake.published[-1][0] == "aaron/perbaikan-iot/ETL-ESP32-001/ticket_resolved"

    # Same alert after resolution creates a brand new ticket
    ok3 = client.post(
        "/api/webhooks/aaron",
        json=payload,
        headers={"X-Webhook-Secret": "top-secret-webhook"},
    )
    assert ok3.status_code == 200
    assert ok3.json()["deduplicated"] is False
    assert ok3.json()["ticket_code"] != t1["ticket_code"]


def test_ticket_manual_logs_and_evidence_upload_via_aaron_minio(
    client: TestClient,
    tech_headers: dict[str, str],
    monkeypatch,
) -> None:
    fake = FakeAaronClient()
    monkeypatch.setattr(settings, "PHOTO_STORAGE_MODE", "auto")
    monkeypatch.setattr("perbaikan_iot.services.ticket_service.get_aaron_client", lambda: fake)

    created = client.post(
        "/api/v1/tickets",
        json={
            "device_serial": "PT-MESIN-01",
            "source_group": "pt",
            "severity": "critical",
            "title": "Conveyor sensor offline",
            "description": "No heartbeat received for 15 minutes",
        },
        headers=tech_headers,
    )
    assert created.status_code == 201
    ticket_id = created.json()["id"]

    # Add technician log -> ingested to Aaron MQTT Hub
    log_resp = client.post(
        f"/api/v1/tickets/{ticket_id}/logs",
        json={"action_type": "part_replaced", "message": "Replaced RS485 transceiver"},
        headers=tech_headers,
    )
    assert log_resp.status_code == 201
    assert len(fake.ingested) == 1

    # Upload evidence image -> uploaded to Aaron MinIO
    ev_resp = client.post(
        f"/api/v1/tickets/{ticket_id}/evidence",
        files={"file": ("evidence.png", make_image_bytes("PNG"), "image/png")},
        headers=tech_headers,
    )
    assert ev_resp.status_code == 200
    ev = ev_resp.json()["evidence_urls"][0]
    assert ev["storage_backend"] == "aaron_minio"
    assert ev["url"].startswith("http://minio:9000/images/")
    assert len(fake.uploads) == 1


def test_repair_photo_uploads_to_aaron_minio_when_configured(
    client: TestClient,
    tech_headers: dict[str, str],
    factory_and_lines: dict,
    monkeypatch,
) -> None:
    fake = FakeAaronClient()
    monkeypatch.setattr(settings, "PHOTO_STORAGE_MODE", "auto")
    monkeypatch.setattr("perbaikan_iot.services.photo_service.get_aaron_client", lambda: fake)
    monkeypatch.setattr("perbaikan_iot.services.repair_service.get_aaron_client", lambda: fake)

    fa = factory_and_lines["factory_a"]
    l1 = factory_and_lines["fa_line_1"]
    dev = client.post(
        "/api/v1/devices",
        json={"mcid": "MINIO-01", "factory_id": fa["id"], "line_id": l1["id"]},
        headers=tech_headers,
    ).json()
    rep = client.post(
        "/api/v1/repairs",
        json={
            "device_id": dev["id"],
            "factory_id": fa["id"],
            "line_id": l1["id"],
            "repair_date": "2026-12-31",
            "problem_category": "sensor_failure",
            "problem": "Sensor drift",
            "status": "pending",
        },
        headers=tech_headers,
    ).json()

    up = client.post(
        f"/api/v1/repairs/{rep['id']}/photos",
        data={"photo_type": "before"},
        files={"file": ("before.png", make_image_bytes("PNG"), "image/png")},
        headers=tech_headers,
    )
    assert up.status_code == 201
    photo = up.json()
    assert photo["storage_backend"] == "aaron_minio"
    assert photo["minio_bucket"] == "images"
    assert photo["external_url"].startswith("http://minio:9000/images/")
    assert len(fake.published) == 1
    assert fake.published[0][0] == "aaron/perbaikan-iot/MINIO-01/repair_created"


def test_settings_homelab_env_composition_and_cors() -> None:
    # Auto-compose URL from POSTGRES_USER / POSTGRES_PASSWORD / PG_HOST / PG_DB
    composed = Settings(
        _env_file=None,
        DATABASE_URL="",
        PG_HOST="postgres",
        PG_PORT=5432,
        POSTGRES_USER="fadb",
        POSTGRES_PASSWORD="secret@123",
        PG_DB="perbaikan_iot",
        SERVER_LAN_IP="192.168.25.105",
        SERVER_TS_IP="100.78.113.53",
        APP_PORT=3106,
    )
    assert composed.sqlalchemy_database_url == (
        "postgresql+psycopg://fadb:secret%40123@postgres:5432/perbaikan_iot"
    )
    origins = composed.cors_origins_list
    assert "http://192.168.25.105:3106" in origins
    assert "http://100.78.113.53:3106" in origins

    # Normalize postgresql:// -> postgresql+psycopg:// when DATABASE_URL is explicitly provided
    normalized = Settings(
        _env_file=None,
        DATABASE_URL="postgresql://fadb:wokeh123@postgres:5432/perbaikan_iot",
    )
    assert normalized.sqlalchemy_database_url == (
        "postgresql+psycopg://fadb:wokeh123@postgres:5432/perbaikan_iot"
    )

    # Default fallback to SQLite when neither DATABASE_URL nor PG_HOST is set
    fallback = Settings(_env_file=None, DATABASE_URL="", PG_HOST="")
    assert fallback.sqlalchemy_database_url == "sqlite:///./dev.db"
