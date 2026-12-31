from fastapi.testclient import TestClient


def test_health_endpoint(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_login_success_and_me(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "AdminPass123!"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["role"] == "admin"

    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["username"] == "admin"


def test_login_invalid_credentials(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "WrongPassword!"},
    )
    assert resp.status_code == 401


def test_inactive_user_blocked(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": "inactive_user", "password": "InactivePass123!"},
    )
    assert resp.status_code == 403


def test_unauthenticated_rejected(client: TestClient) -> None:
    assert client.get("/api/v1/devices").status_code == 401
    assert client.get("/api/v1/dashboard/summary").status_code == 401
    assert client.get("/api/v1/reports/repairs").status_code == 401


def test_rbac_technician_restrictions(
    client: TestClient,
    admin_headers: dict[str, str],
    tech_headers: dict[str, str],
) -> None:
    # Technician cannot create factories
    resp = client.post(
        "/api/v1/factories",
        json={"name": "Unauthorized Factory", "code": "UF"},
        headers=tech_headers,
    )
    assert resp.status_code == 403

    # Technician cannot access user management
    assert client.get("/api/v1/users", headers=tech_headers).status_code == 403
    assert (
        client.post(
            "/api/v1/users",
            json={"username": "newu", "password": "StrongPassword1!", "role": "technician"},
            headers=tech_headers,
        ).status_code
        == 403
    )

    # Technician cannot update system settings
    assert (
        client.patch(
            "/api/v1/settings",
            json={"allow_technician_device_registration": False},
            headers=tech_headers,
        ).status_code
        == 403
    )

    # Technician cannot view activity logs
    assert client.get("/api/v1/activity-logs", headers=tech_headers).status_code == 403

    # Admin can manage users and settings
    users_resp = client.get("/api/v1/users", headers=admin_headers)
    assert users_resp.status_code == 200
    assert len(users_resp.json()) >= 4

    settings_resp = client.patch(
        "/api/v1/settings",
        json={"require_photo_before": True},
        headers=admin_headers,
    )
    assert settings_resp.status_code == 200
    assert settings_resp.json()["require_photo_before"] is True
