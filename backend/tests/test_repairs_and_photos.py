from fastapi.testclient import TestClient

from perbaikan_iot.core.config import settings
from tests.conftest import make_image_bytes


def test_repair_lifecycle_history_and_technician_derivation(
    client: TestClient,
    admin_headers: dict[str, str],
    tech_headers: dict[str, str],
    tech2_headers: dict[str, str],
    factory_and_lines: dict,
) -> None:
    fa = factory_and_lines["factory_a"]
    l1 = factory_and_lines["fa_line_1"]
    l2 = factory_and_lines["fa_line_2"]

    device = client.post(
        "/api/v1/devices",
        json={"mcid": "MCID001", "mac_address": "AA:BB:CC:11:22:33", "factory_id": fa["id"], "line_id": l1["id"]},
        headers=tech_headers,
    ).json()

    # First repair (includes spoofed technician_id field which must be ignored)
    r1 = client.post(
        "/api/v1/repairs",
        json={
            "device_id": device["id"],
            "factory_id": fa["id"],
            "line_id": l1["id"],
            "repair_date": "2026-12-10",
            "problem_category": "power_supply",
            "problem": "Device will not power on",
            "repair_action": "Replaced power supply",
            "status": "completed",
            "technician_id": "00000000-0000-0000-0000-000000000000",
        },
        headers=tech_headers,
    )
    assert r1.status_code == 201
    r1_data = r1.json()
    assert r1_data["technician_username"] == "tech1"

    # Second repair on same device keeps first repair intact
    r2 = client.post(
        "/api/v1/repairs",
        json={
            "device_id": device["id"],
            "factory_id": fa["id"],
            "line_id": l1["id"],
            "repair_date": "2026-12-20",
            "problem_category": "network_communication",
            "problem": "MQTT disconnected",
            "repair_action": "",
            "status": "pending",
        },
        headers=tech_headers,
    )
    assert r2.status_code == 201
    r2_data = r2.json()

    history = client.get(f"/api/v1/devices/{device['id']}/repairs", headers=tech_headers)
    assert history.status_code == 200
    assert len(history.json()) == 2

    # Location mismatch rejected unless update_device_location=True
    mismatch = client.post(
        "/api/v1/repairs",
        json={
            "device_id": device["id"],
            "factory_id": fa["id"],
            "line_id": l2["id"],
            "repair_date": "2026-12-22",
            "problem_category": "sensor_failure",
            "problem": "Drift reading",
            "status": "pending",
        },
        headers=tech_headers,
    )
    assert mismatch.status_code == 400

    # Relocate explicitly
    relocated = client.post(
        "/api/v1/repairs",
        json={
            "device_id": device["id"],
            "factory_id": fa["id"],
            "line_id": l2["id"],
            "update_device_location": True,
            "repair_date": "2026-12-22",
            "problem_category": "sensor_failure",
            "problem": "Drift reading",
            "status": "in_progress",
        },
        headers=tech_headers,
    )
    assert relocated.status_code == 201
    assert client.get(f"/api/v1/devices/{device['id']}", headers=tech_headers).json()["line_id"] == l2["id"]

    # Other technician cannot edit tech1's repair when policy is False
    deny_edit = client.patch(
        f"/api/v1/repairs/{r2_data['id']}",
        json={"status": "in_progress"},
        headers=tech2_headers,
    )
    assert deny_edit.status_code == 403

    # Owner updates status -> logged in activity log
    upd = client.patch(
        f"/api/v1/repairs/{r2_data['id']}",
        json={"repair_action": "Reconfigured broker credentials", "status": "completed"},
        headers=tech_headers,
    )
    assert upd.status_code == 200
    assert upd.json()["status"] == "completed"

    logs = client.get("/api/v1/activity-logs?action=repair_status_changed", headers=admin_headers)
    assert any("pending -> completed" in row["description"] for row in logs.json())

    # Technician cannot cancel; Admin soft-cancels and record remains visible with include_cancelled=true
    assert (
        client.post(
            f"/api/v1/repairs/{r2_data['id']}/cancel",
            json={"reason": "Duplicate entry"},
            headers=tech_headers,
        ).status_code
        == 403
    )
    cancel = client.post(
        f"/api/v1/repairs/{r2_data['id']}/cancel",
        json={"reason": "Duplicate entry"},
        headers=admin_headers,
    )
    assert cancel.status_code == 200
    assert cancel.json()["is_cancelled"] is True
    assert cancel.json()["status"] == "cancelled"

    active_hist = client.get(f"/api/v1/devices/{device['id']}/repairs", headers=admin_headers).json()
    all_hist = client.get(
        f"/api/v1/devices/{device['id']}/repairs?include_cancelled=true", headers=admin_headers
    ).json()
    assert len(active_hist) == 2
    assert len(all_hist) == 3


def test_photo_upload_validation_and_protected_download(
    client: TestClient,
    tech_headers: dict[str, str],
    factory_and_lines: dict,
    monkeypatch,
) -> None:
    fa = factory_and_lines["factory_a"]
    l1 = factory_and_lines["fa_line_1"]
    device = client.post(
        "/api/v1/devices",
        json={"mcid": "PHOTO1", "factory_id": fa["id"], "line_id": l1["id"]},
        headers=tech_headers,
    ).json()
    repair = client.post(
        "/api/v1/repairs",
        json={
            "device_id": device["id"],
            "factory_id": fa["id"],
            "line_id": l1["id"],
            "repair_date": "2026-12-25",
            "problem_category": "physical_damage",
            "problem": "Cracked casing",
            "status": "pending",
        },
        headers=tech_headers,
    ).json()

    # Valid PNG upload
    png_bytes = make_image_bytes("PNG")
    up_ok = client.post(
        f"/api/v1/repairs/{repair['id']}/photos",
        data={"photo_type": "before"},
        files={"file": ("../../evil.png", png_bytes, "image/png")},
        headers=tech_headers,
    )
    assert up_ok.status_code == 201
    photo = up_ok.json()
    assert photo["content_type"] == "image/png"

    # Unauthenticated download rejected
    assert client.get(photo["download_url"]).status_code == 401

    # Authenticated download succeeds
    dl = client.get(photo["download_url"], headers=tech_headers)
    assert dl.status_code == 200
    assert dl.headers["content-type"] == "image/png"
    assert dl.headers["x-content-type-options"] == "nosniff"
    assert dl.content == png_bytes

    # Spoofed extension with plain text rejected
    spoof = client.post(
        f"/api/v1/repairs/{repair['id']}/photos",
        data={"photo_type": "after"},
        files={"file": ("fake.jpg", b"not actually an image", "image/jpeg")},
        headers=tech_headers,
    )
    assert spoof.status_code == 400

    # Oversized upload rejected (set limit to 0.0001 MB via monkeypatch)
    monkeypatch.setattr(settings, "MAX_PHOTO_SIZE_MB", 0)
    too_big = client.post(
        f"/api/v1/repairs/{repair['id']}/photos",
        data={"photo_type": "after"},
        files={"file": ("big.png", png_bytes, "image/png")},
        headers=tech_headers,
    )
    assert too_big.status_code == 413
