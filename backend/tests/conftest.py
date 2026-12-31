from collections.abc import Generator
from pathlib import Path
import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from perbaikan_iot.core.config import settings
from perbaikan_iot.core.database import Base, get_db
from perbaikan_iot.core.security import hash_password
from perbaikan_iot.main import app
from perbaikan_iot.models.user import User
from perbaikan_iot.services.settings_service import SettingsService


def make_image_bytes(fmt: str = "PNG", size: tuple[int, int] = (32, 32), color: str = "blue") -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color=color).save(buf, format=fmt)
    return buf.getvalue()


@pytest.fixture()
def test_db_session(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[Session, None, None]:
    db_file = tmp_path / "test_iot_repair.db"
    photo_dir = tmp_path / "photos"
    photo_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(settings, "PHOTO_STORAGE", str(photo_dir))

    engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, class_=Session)
    Base.metadata.create_all(bind=engine)

    session = TestingSessionLocal()
    try:
        SettingsService(session).ensure_defaults()
        session.add(
            User(
                username="admin",
                full_name="Admin User",
                password_hash=hash_password("AdminPass123!"),
                role="admin",
                is_active=True,
            )
        )
        session.add(
            User(
                username="tech1",
                full_name="Technician One",
                password_hash=hash_password("TechPass123!"),
                role="technician",
                is_active=True,
            )
        )
        session.add(
            User(
                username="tech2",
                full_name="Technician Two",
                password_hash=hash_password("TechPass456!"),
                role="technician",
                is_active=True,
            )
        )
        session.add(
            User(
                username="inactive_user",
                full_name="Inactive User",
                password_hash=hash_password("InactivePass123!"),
                role="technician",
                is_active=False,
            )
        )
        session.commit()
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def client(test_db_session: Session) -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Session, None, None]:
        yield test_db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def _login_headers(client: TestClient, username: str, password: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin_headers(client: TestClient) -> dict[str, str]:
    return _login_headers(client, "admin", "AdminPass123!")


@pytest.fixture()
def tech_headers(client: TestClient) -> dict[str, str]:
    return _login_headers(client, "tech1", "TechPass123!")


@pytest.fixture()
def tech2_headers(client: TestClient) -> dict[str, str]:
    return _login_headers(client, "tech2", "TechPass456!")


@pytest.fixture()
def factory_and_lines(client: TestClient, admin_headers: dict[str, str]) -> dict:
    fa = client.post(
        "/api/v1/factories", json={"name": "Factory A", "code": "FAC-A"}, headers=admin_headers
    ).json()
    fb = client.post(
        "/api/v1/factories", json={"name": "Factory B", "code": "FAC-B"}, headers=admin_headers
    ).json()
    fa_l1 = client.post(
        f"/api/v1/factories/{fa['id']}/lines",
        json={"name": "Line 01", "code": "L01"},
        headers=admin_headers,
    ).json()
    fa_l2 = client.post(
        f"/api/v1/factories/{fa['id']}/lines",
        json={"name": "Line 02", "code": "L02"},
        headers=admin_headers,
    ).json()
    fb_l1 = client.post(
        f"/api/v1/factories/{fb['id']}/lines",
        json={"name": "Line 01", "code": "L01"},
        headers=admin_headers,
    ).json()
    return {
        "factory_a": fa,
        "factory_b": fb,
        "fa_line_1": fa_l1,
        "fa_line_2": fa_l2,
        "fb_line_1": fb_l1,
    }
