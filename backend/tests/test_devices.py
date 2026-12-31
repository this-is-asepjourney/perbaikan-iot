from fastapi.testclient import TestClient


def test_register_normalize_and_lookup_device(
    client: TestClient,
    tech_headers: dict[str, str],
    factory_and_lines: dict,
) -> None:
    fa = factory_and_lines["factory_a"]
    l1 = factory_and_lines["fa_line_1"]

    create_resp = client.post(
        "/api/v1/devices",
        json={
            "mcid": "  mcid001  ",
            "mac_address": "aa-bb-cc-11-22-33",
            "factory_id": fa["id"],
            "line_id": l1["id"],
        },
        headers=tech_headers,
    )
    assert create_resp.status_code == 201
    device = create_resp.json()
    assert device["mcid"] == "MCID001"
    assert device["mac_address"] == "AA:BB:CC:11:22:33"

    # Lookup by MCID (case insensitive)
    look_mcid = client.get("/api/v1/devices/lookup?mcid=mcid001", headers=tech_headers)
    assert look_mcid.status_code == 200
    assert look_mcid.json()["found"] is True
    assert look_mcid.json()["device"]["id"] == device["id"]

    # Lookup by MAC (alternate separator)
    look_mac = client.get("/api/v1/devices/lookup?mac_address=aa:bb:cc:11:22:33", headers=tech_headers)
    assert look_mac.status_code == 200
    assert look_mac.json()["found"] is True
    assert look_mac.json()["device"]["id"] == device["id"]

    # Generic q lookup
    look_q = client.get("/api/v1/devices/lookup?q=AABBCC112233", headers=tech_headers)
    assert look_q.status_code == 200
    assert look_q.json()["found"] is True

    # Missing device returns found=False
    miss = client.get("/api/v1/devices/lookup?mcid=UNKNOWN999", headers=tech_headers)
    assert miss.status_code == 200
    assert miss.json()["found"] is False

    # Duplicate MCID or MAC returns 409
    dup_mcid = client.post(
        "/api/v1/devices",
        json={
            "mcid": "MCID001",
            "mac_address": "AA:BB:CC:11:22:99",
            "factory_id": fa["id"],
            "line_id": l1["id"],
        },
        headers=tech_headers,
    )
    assert dup_mcid.status_code == 409

    dup_mac = client.post(
        "/api/v1/devices",
        json={
            "mcid": "MCID999",
            "mac_address": "AA:BB:CC:11:22:33",
            "factory_id": fa["id"],
            "line_id": l1["id"],
        },
        headers=tech_headers,
    )
    assert dup_mac.status_code == 409


def test_single_identifier_exception_and_null_uniqueness(
    client: TestClient,
    tech_headers: dict[str, str],
    factory_and_lines: dict,
) -> None:
    fa = factory_and_lines["factory_a"]
    l1 = factory_and_lines["fa_line_1"]

    # Two devices with only MCID (NULL MAC) allowed
    d1 = client.post(
        "/api/v1/devices",
        json={"mcid": "ONLYMCID1", "mac_address": "   ", "factory_id": fa["id"], "line_id": l1["id"]},
        headers=tech_headers,
    )
    d2 = client.post(
        "/api/v1/devices",
        json={"mcid": "ONLYMCID2", "mac_address": "", "factory_id": fa["id"], "line_id": l1["id"]},
        headers=tech_headers,
    )
    assert d1.status_code == 201
    assert d2.status_code == 201
    assert d1.json()["mac_address"] is None
    assert d2.json()["mac_address"] is None

    # Neither identifier provided rejected
    bad = client.post(
        "/api/v1/devices",
        json={"mcid": "", "mac_address": "", "factory_id": fa["id"], "line_id": l1["id"]},
        headers=tech_headers,
    )
    assert bad.status_code == 422


def test_cross_factory_line_rejected(
    client: TestClient,
    tech_headers: dict[str, str],
    factory_and_lines: dict,
) -> None:
    fa = factory_and_lines["factory_a"]
    fb_l1 = factory_and_lines["fb_line_1"]
    resp = client.post(
        "/api/v1/devices",
        json={"mcid": "BADLOC1", "factory_id": fa["id"], "line_id": fb_l1["id"]},
        headers=tech_headers,
    )
    assert resp.status_code == 400


def test_device_identity_change_audited_and_policy_toggle(
    client: TestClient,
    admin_headers: dict[str, str],
    tech_headers: dict[str, str],
    factory_and_lines: dict,
) -> None:
    fa = factory_and_lines["factory_a"]
    l1 = factory_and_lines["fa_line_1"]

    dev = client.post(
        "/api/v1/devices",
        json={"mcid": "OLDMCID", "mac_address": "11:22:33:44:55:66", "factory_id": fa["id"], "line_id": l1["id"]},
        headers=tech_headers,
    ).json()

    upd = client.put(
        f"/api/v1/devices/{dev['id']}",
        json={"mcid": "NEWMCID"},
        headers=admin_headers,
    )
    assert upd.status_code == 200
    assert upd.json()["mcid"] == "NEWMCID"

    logs = client.get("/api/v1/activity-logs?action=device_identity_updated", headers=admin_headers)
    assert logs.status_code == 200
    assert any("OLDMCID" in row["description"] and "NEWMCID" in row["description"] for row in logs.json())

    # Disable technician registration
    client.patch(
        "/api/v1/settings",
        json={"allow_technician_device_registration": False},
        headers=admin_headers,
    )
    blocked = client.post(
        "/api/v1/devices",
        json={"mcid": "TECHBLOCK", "factory_id": fa["id"], "line_id": l1["id"]},
        headers=tech_headers,
    )
    assert blocked.status_code == 403
