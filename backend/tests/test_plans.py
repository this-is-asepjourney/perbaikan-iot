from fastapi.testclient import TestClient


def test_daily_repair_plan_crud(
    client: TestClient,
    tech_headers: dict[str, str],
    factory_and_lines: dict,
) -> None:
    fa = factory_and_lines["factory_a"]
    l1 = factory_and_lines["fa_line_1"]

    # Register a device first
    dev_resp = client.post(
        "/api/v1/devices",
        json={
            "mcid": "PLAN-DEV-001",
            "mac_address": "aa:bb:cc:dd:ee:01",
            "factory_id": fa["id"],
            "line_id": l1["id"],
        },
        headers=tech_headers,
    )
    assert dev_resp.status_code == 201
    device = dev_resp.json()

    # Add device to plan for a specific date
    create_resp = client.post(
        "/api/v1/plans",
        json={
            "plan_date": "2026-12-31",
            "device_serial": "PLAN-DEV-001",
            "priority": "high",
            "assigned_to": "Budi",
            "notes": "Ganti modul WiFi",
        },
        headers=tech_headers,
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["device_serial"] == "PLAN-DEV-001"
    assert created["device_id"] == device["id"]
    assert created["priority"] == "high"
    assert created["status"] == "planned"
    assert created["factory_name"] == fa["name"]

    # Duplicate on the same date should return 409
    dup_resp = client.post(
        "/api/v1/plans",
        json={
            "plan_date": "2026-12-31",
            "device_serial": "PLAN-DEV-001",
        },
        headers=tech_headers,
    )
    assert dup_resp.status_code == 409

    # List plans for that date
    list_resp = client.get("/api/v1/plans?plan_date=2026-12-31", headers=tech_headers)
    assert list_resp.status_code == 200
    items = list_resp.json()
    assert len(items) == 1
    assert items[0]["id"] == created["id"]

    # Update status to in_progress -> done
    patch_resp = client.patch(
        f"/api/v1/plans/{created['id']}",
        json={"status": "done", "notes": "Sudah diganti dan normal"},
        headers=tech_headers,
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["status"] == "done"
    assert patch_resp.json()["notes"] == "Sudah diganti dan normal"

    # Delete plan item
    del_resp = client.delete(f"/api/v1/plans/{created['id']}", headers=tech_headers)
    assert del_resp.status_code == 204

    list_after = client.get("/api/v1/plans?plan_date=2026-12-31", headers=tech_headers)
    assert list_after.status_code == 200
    assert list_after.json() == []
