"""Fixture dùng chung. Mỗi test chạy trên một CSDL SQLite riêng (file tạm)."""
import itertools
import time

import jwt
import pytest
from fastapi.testclient import TestClient

SECRET = "test-secret"
API = "/api/v1"

ALL_PERMISSIONS = [
    "equipment:read", "equipment:write", "equipment:update_status",
    "equipment_type:write",
    "safety:read", "safety:write",
    "notification:read", "notification:send",
]

_counter = itertools.count(1)


def _token(permissions, secret=SECRET, ttl=3600):
    return jwt.encode(
        {"sub": "1", "roles": ["TEST"], "permissions": list(permissions),
         "exp": int(time.time()) + ttl},
        secret, algorithm="HS256",
    )


@pytest.fixture(autouse=True)
def _khong_gui_mail_that(monkeypatch):
    """Biến môi trường của máy chạy test không được làm test gửi email thật."""
    for name in ("SMTP_HOST", "ALERT_EMAIL_TO"):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture()
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setenv("JWT_SECRET", SECRET)
    monkeypatch.setenv("AUTO_CREATE_TABLES", "true")
    from app.main import create_app

    application = create_app()
    yield application
    application.state.engine.dispose()


@pytest.fixture()
def client(app):
    return TestClient(app)


@pytest.fixture()
def headers():
    def _make(*permissions):
        return {"Authorization": "Bearer " + _token(permissions)}
    return _make


@pytest.fixture()
def full(headers):
    """Header của người dùng có đủ mọi quyền."""
    return headers(*ALL_PERMISSIONS)


@pytest.fixture()
def make_type(client, full):
    """Tạo loại thiết bị qua API, trả về data."""
    def _make(code=None, category="FIRE_EXTINGUISHING_EQUIPMENT", cycle=180):
        n = next(_counter)
        r = client.post(f"{API}/equipment-types", headers=full, json={
            "code": code or f"LOAI-{n}", "name": f"Loại {n}",
            "category": category, "maintenance_cycle_days": cycle,
        })
        assert r.status_code == 201, r.json()
        return r.json()["data"]
    return _make


@pytest.fixture()
def make_equipment(client, full, make_type):
    """Tạo thiết bị qua API (tự tạo loại nếu chưa truyền), trả về data."""
    def _make(type_id=None, facility_id=1, code=None, **extra):
        if type_id is None:
            type_id = make_type()["equipment_type_id"]
        n = next(_counter)
        body = {"code": code or f"TB-{n}", "facility_id": facility_id,
                "equipment_type_id": type_id, "name": f"Thiết bị {n}", **extra}
        r = client.post(f"{API}/equipment", headers=full, json=body)
        assert r.status_code == 201, r.json()
        return r.json()["data"]
    return _make


@pytest.fixture()
def add_maintenance(client, full):
    """Ghi lần bảo dưỡng, trả về response."""
    def _add(equipment_id, **extra):
        body = {"equipment_id": equipment_id, "maintenance_date": "2026-12-05",
                "maintenance_type": "PERIODIC", **extra}
        return client.post(f"{API}/equipment-maintenances", headers=full, json=body)
    return _add


@pytest.fixture()
def add_certificate(client, full):
    """Thêm giấy kiểm định, trả về response."""
    def _add(equipment_id, **extra):
        body = {"equipment_id": equipment_id, "certificate_no": f"GKD-{next(_counter)}",
                "issued_date": "2026-01-01", "expiry_date": "2027-01-01", **extra}
        return client.post(f"{API}/equipment-certificates", headers=full, json=body)
    return _add


@pytest.fixture()
def make_condition(client, full):
    """Tạo điều kiện an toàn qua API, trả về data."""
    def _make(code=None):
        n = next(_counter)
        r = client.post(f"{API}/safety-conditions", headers=full, json={
            "code": code or f"DK-{n}", "name": f"Điều kiện {n}", "category": "Quản lý"})
        assert r.status_code == 201, r.json()
        return r.json()["data"]
    return _make
