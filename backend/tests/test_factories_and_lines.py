from fastapi.testclient import TestClient


def test_create_and_list_factories_and_lines(
    client: TestClient,
    admin_headers: dict[str, str],
    tech_headers: dict[str, str],
) -> None:
    f_resp = client.post(
        "/api/v1/factories",
        json={"name": "Factory Alpha", "code": "fac-alpha"},
        headers=admin_headers,
    )
    assert f_resp.status_code == 201
    factory = f_resp.json()
    assert factory["code"] == "FAC-ALPHA"

    # Duplicate code rejected
    dup = client.post(
        "/api/v1/factories",
        json={"name": "Other Name", "code": "FAC-ALPHA"},
        headers=admin_headers,
    )
    assert dup.status_code == 409

    l_resp = client.post(
        f"/api/v1/factories/{factory['id']}/lines",
        json={"name": "Line 01", "code": "l01"},
        headers=admin_headers,
    )
    assert l_resp.status_code == 201
    assert l_resp.json()["code"] == "L01"

    # Duplicate line code in same factory rejected
    dup_line = client.post(
        f"/api/v1/factories/{factory['id']}/lines",
        json={"name": "Line X", "code": "L01"},
        headers=admin_headers,
    )
    assert dup_line.status_code == 409

    # Technician can read factories & lines
    factories = client.get("/api/v1/factories", headers=tech_headers)
    assert factories.status_code == 200
    assert factories.json()[0]["line_count"] == 1

    lines = client.get(f"/api/v1/factories/{factory['id']}/lines", headers=tech_headers)
    assert lines.status_code == 200
    assert len(lines.json()) == 1
