import io

from fastapi.testclient import TestClient
from openpyxl import load_workbook

from tests.conftest import make_image_bytes


def test_blueprint_section_17_acceptance_criteria(
    client: TestClient,
    admin_headers: dict[str, str],
    tech_headers: dict[str, str],
    factory_and_lines: dict,
) -> None:
    """Covers all 12 acceptance criteria rows from Blueprint Section 17."""
    fa = factory_and_lines["factory_a"]
    fb = factory_and_lines["factory_b"]
    fa_l1 = factory_and_lines["fa_line_1"]
    fb_l1 = factory_and_lines["fb_line_1"]

    # 3. Scan new device -> not found -> register
    scan_new = client.get("/api/v1/devices/lookup?mcid=ACC001", headers=tech_headers)
    assert scan_new.status_code == 200 and scan_new.json()["found"] is False

    reg = client.post(
        "/api/v1/devices",
        json={"mcid": "ACC001", "mac_address": "DE:AD:BE:EF:00:01", "factory_id": fa["id"], "line_id": fa_l1["id"]},
        headers=tech_headers,
    )
    assert reg.status_code == 201
    device = reg.json()

    # 1. Scan registered MCID
    by_mcid = client.get("/api/v1/devices/lookup?mcid=ACC001", headers=tech_headers)
    assert by_mcid.json()["found"] is True and by_mcid.json()["device"]["id"] == device["id"]

    # 2. Scan registered MAC
    by_mac = client.get("/api/v1/devices/lookup?mac_address=DE:AD:BE:EF:00:01", headers=tech_headers)
    assert by_mac.json()["found"] is True and by_mac.json()["device"]["id"] == device["id"]

    # 4. Scan same device again -> duplicate registration rejected
    dup = client.post(
        "/api/v1/devices",
        json={"mcid": "ACC001", "mac_address": "DE:AD:BE:EF:00:01", "factory_id": fa["id"], "line_id": fa_l1["id"]},
        headers=tech_headers,
    )
    assert dup.status_code == 409

    # 5. Submit repair
    r1 = client.post(
        "/api/v1/repairs",
        json={
            "device_id": device["id"],
            "factory_id": fa["id"],
            "line_id": fa_l1["id"],
            "repair_date": "2026-12-30",
            "problem_category": "hardware_failure",
            "problem": "Power failure",
            "repair_action": "Replaced capacitor",
            "status": "completed",
        },
        headers=tech_headers,
    )
    assert r1.status_code == 201

    # 6. Upload photo & view by authorized user
    up = client.post(
        f"/api/v1/repairs/{r1.json()['id']}/photos",
        data={"photo_type": "before"},
        files={"file": ("before.jpg", make_image_bytes("JPEG"), "image/jpeg")},
        headers=tech_headers,
    )
    assert up.status_code == 201
    assert client.get(up.json()["download_url"], headers=admin_headers).status_code == 200
    assert client.get(up.json()["download_url"]).status_code == 401

    # 7. Repair same device again -> new history record created
    r2 = client.post(
        "/api/v1/repairs",
        json={
            "device_id": device["id"],
            "factory_id": fa["id"],
            "line_id": fa_l1["id"],
            "repair_date": "2026-12-31",
            "problem_category": "firmware_software",
            "problem": "Boot loop",
            "repair_action": "Reflashed firmware",
            "status": "completed",
        },
        headers=tech_headers,
    )
    assert r2.status_code == 201
    assert len(client.get(f"/api/v1/devices/{device['id']}/repairs", headers=tech_headers).json()) == 2

    # 8. Search MCID
    search = client.get("/api/v1/repairs?mcid=ACC001", headers=tech_headers)
    assert len(search.json()) == 2

    # 9. Filter factory
    other_dev = client.post(
        "/api/v1/devices",
        json={"mcid": "ACC002", "factory_id": fb["id"], "line_id": fb_l1["id"]},
        headers=tech_headers,
    ).json()
    client.post(
        "/api/v1/repairs",
        json={
            "device_id": other_dev["id"],
            "factory_id": fb["id"],
            "line_id": fb_l1["id"],
            "repair_date": "2026-12-31",
            "problem_category": "other",
            "problem": "Loose mount",
            "status": "pending",
        },
        headers=tech_headers,
    )
    fac_filter = client.get(f"/api/v1/repairs?factory_id={fb['id']}", headers=tech_headers)
    assert len(fac_filter.json()) == 1 and fac_filter.json()[0]["mcid"] == "ACC002"

    # 10. Export Excel matching filter
    xlsx = client.get(f"/api/v1/reports/export?format=xlsx&factory_id={fa['id']}", headers=tech_headers)
    wb = load_workbook(io.BytesIO(xlsx.content))
    ws = wb.active
    assert ws.max_row == 3  # header + 2 Factory A repairs

    # 11. Technician permissions enforced
    assert client.post("/api/v1/factories", json={"name": "X", "code": "X"}, headers=tech_headers).status_code == 403
    assert client.get("/api/v1/users", headers=tech_headers).status_code == 403

    # 12. Admin permissions enforced
    assert client.post("/api/v1/factories", json={"name": "Factory C", "code": "FAC-C"}, headers=admin_headers).status_code == 201
    assert client.get("/api/v1/users", headers=admin_headers).status_code == 200
