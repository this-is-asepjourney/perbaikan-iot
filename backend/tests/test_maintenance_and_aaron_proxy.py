from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from tests.test_aaron_webhook_and_tickets import FakeAaronClient


def test_preventive_maintenance_lifecycle(
    client: TestClient,
    tech_headers: dict[str, str],
    monkeypatch,
) -> None:
    fake = FakeAaronClient()
    monkeypatch.setattr("perbaikan_iot.services.maintenance_service.get_aaron_client", lambda: fake)

    past_due = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
    created = client.post(
        "/api/v1/maintenance",
        json={
            "device_serial": "ETL-ESP32-001",
            "task_name": "Clean DHT11 enclosure & check PSU",
            "interval_days": 30,
            "next_due_at": past_due,
            "assigned_to": "tech1",
        },
        headers=tech_headers,
    )
    assert created.status_code == 201
    sched = created.json()
    assert sched["effective_status"] == "overdue"

    # Complete advances next_due_at by interval_days and publishes maintenance_done
    done = client.post(
        f"/api/v1/maintenance/{sched['id']}/complete",
        json={"notes": "Cleaned dust filter, voltages nominal"},
        headers=tech_headers,
    )
    assert done.status_code == 200
    body = done.json()
    assert body["last_done_at"] is not None
    assert body["effective_status"] == "scheduled"
    assert len(fake.published) == 1
    assert fake.published[0][0] == "aaron/perbaikan-iot/ETL-ESP32-001/maintenance_done"


def test_aaron_proxy_endpoints_and_admin_backup(
    client: TestClient,
    admin_headers: dict[str, str],
    tech_headers: dict[str, str],
    monkeypatch,
) -> None:
    fake = FakeAaronClient()
    monkeypatch.setattr("perbaikan_iot.api.v1.aaron.get_aaron_client", lambda: fake)

    st = client.get("/api/v1/aaron/status", headers=tech_headers)
    assert st.status_code == 200
    assert st.json()["configured"] is True
    assert st.json()["reachable"] is True
    assert st.json()["server_pulse"]["status"] == "healthy"

    live_dev = client.get("/api/v1/aaron/devices/live", headers=tech_headers)
    assert live_dev.status_code == 200
    assert live_dev.json()["eternal"]["devices"][0]["mcid"] == "ETL-ESP32-001"
    assert live_dev.json()["errors"] == []

    logs = client.get("/api/v1/aaron/mqtt/logs?group=eternal&device=ETL-ESP32-001", headers=tech_headers)
    assert logs.status_code == 200
    assert len(logs.json()) == 1

    live_mqtt = client.get("/api/v1/aaron/mqtt/live?group=aaron", headers=tech_headers)
    assert live_mqtt.status_code == 200

    test_pub = client.post(
        "/api/v1/aaron/mqtt/test",
        json={"device_serial": "ETL-ESP32-001", "event": "integration_check", "message": "ok"},
        headers=tech_headers,
    )
    assert test_pub.status_code == 200
    assert test_pub.json()["topic"] == "aaron/perbaikan-iot/ETL-ESP32-001/integration_check"
    assert len(fake.ingested) == 1

    # Technician cannot trigger database backup
    assert client.post("/api/v1/aaron/backup", headers=tech_headers).status_code == 403

    # Admin triggers streaming PostgreSQL backup via Aaron Core
    bk = client.post("/api/v1/aaron/backup", headers=admin_headers)
    assert bk.status_code == 200
    assert bk.json()["database_name"] == "perbaikan_iot"
    assert fake.backups == [("perbaikan_iot", "postgresql")]


def test_aaron_upstream_401_maps_to_502_not_401(
    client: TestClient,
    tech_headers: dict[str, str],
    monkeypatch,
) -> None:
    import httpx
    from perbaikan_iot.services.aaron_client import AaronCoreClient

    class FakeResponse:
        status_code = 401
        text = '{"detail":"Invalid X-Aaron-Key"}'

        def json(self):
            return {"detail": "Invalid X-Aaron-Key"}

    class FakeHttpClient:
        def __init__(self, **_kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def request(self, *_args, **_kwargs):
            return FakeResponse()

    monkeypatch.setattr(httpx, "Client", FakeHttpClient)
    bad_client = AaronCoreClient(base_url="http://aaron-core:8090", api_key="wrong-key")
    monkeypatch.setattr("perbaikan_iot.api.v1.aaron.get_aaron_client", lambda: bad_client)

    # Must NEVER return 401 to the frontend (which would log the user out!)
    live_resp = client.get("/api/v1/aaron/mqtt/live", headers=tech_headers)
    assert live_resp.status_code == 502
    assert "X-Aaron-Key" in live_resp.json()["detail"]

    logs_resp = client.get("/api/v1/aaron/mqtt/logs", headers=tech_headers)
    assert logs_resp.status_code == 502
    assert "X-Aaron-Key" in logs_resp.json()["detail"]

    status_resp = client.get("/api/v1/aaron/status", headers=tech_headers)
    assert status_resp.status_code == 200
    assert status_resp.json()["reachable"] is False
    assert "X-Aaron-Key" in status_resp.json()["error"]
