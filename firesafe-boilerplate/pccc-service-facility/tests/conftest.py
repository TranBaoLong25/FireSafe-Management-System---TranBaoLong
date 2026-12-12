"""Fixture dùng chung. Mỗi test chạy trên một CSDL SQLite riêng (file tạm)."""
import itertools
import time

import jwt
import pytest
from fastapi.testclient import TestClient

SECRET = "test-secret"
API = "/api/v1"
ALL_PERMISSIONS = [
    "facility:read", "facility:write", "facility:delete", "facility:restore",
    "dossier:read", "dossier:write", "dossier:delete", "dossier:restore",
    "audit:read",
]
# Quyền của chủ cơ sở (vai trò REPRESENTATIVE): xem cơ sở, quản lý hồ sơ của mình
OWNER_PERMISSIONS = ["facility:read", "dossier:read", "dossier:write", "audit:read"]

_counter = itertools.count(1)


def _token(permissions, secret=SECRET, ttl=3600, sub="1", roles=("TEST",)):
    return jwt.encode(
        {"sub": sub, "roles": list(roles), "permissions": list(permissions),
         "exp": int(time.time()) + ttl},
        secret, algorithm="HS256",
    )


@pytest.fixture()
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setenv("JWT_SECRET", SECRET)
    monkeypatch.setenv("AUTO_CREATE_TABLES", "true")
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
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
def as_user():
    """Header của một người dùng cụ thể: as_user(7, ["REPRESENTATIVE"], *quyền)."""
    def _make(user_id, roles, *permissions):
        return {"Authorization": "Bearer " + _token(permissions, sub=str(user_id), roles=roles)}
    return _make


@pytest.fixture()
def full(headers):
    return headers(*ALL_PERMISSIONS)


@pytest.fixture()
def post(client, full):
    """POST tới một tài nguyên, kiểm tra 201 và trả về `data`."""
    def _post(path, **body):
        r = client.post(f"{API}/{path}", headers=full, json=body)
        assert r.status_code == 201, r.json()
        return r.json()["data"]
    return _post


@pytest.fixture()
def make_type(post):
    def _make(default_risk_level=None):
        n = next(_counter)
        body = {"code": f"FT-{n}", "name": f"Loại hình {n}"}
        if default_risk_level:
            body["default_risk_level"] = default_risk_level
        return post("facility-types", **body)["facility_type_id"]
    return _make


@pytest.fixture()
def make_facility(post, make_type):
    def _make(facility_type_id=None, **extra):
        n = next(_counter)
        body = {"code": f"CS-{n}", "name": f"Cơ sở {n}",
                "facility_type_id": facility_type_id or make_type(), **extra}
        return post("facilities", **body)["facility_id"]
    return _make


@pytest.fixture()
def make_dossier(post, make_facility):
    def _make(facility_id=None):
        return post("dossiers", facility_id=facility_id or make_facility())["dossier_id"]
    return _make


@pytest.fixture()
def make_doc_type(post):
    def _make(has_expiry=False):
        n = next(_counter)
        return post("document-types", code=f"DT-{n}", name=f"Loại tài liệu {n}",
                    has_expiry=has_expiry)["document_type_id"]
    return _make


@pytest.fixture()
def make_document(post, make_dossier, make_doc_type):
    def _make(dossier_id=None, document_type_id=None, **extra):
        body = {"dossier_id": dossier_id or make_dossier(),
                "document_type_id": document_type_id or make_doc_type(),
                "title": "Giấy phép PCCC", **extra}
        return post("documents", **body)["document_id"]
    return _make
