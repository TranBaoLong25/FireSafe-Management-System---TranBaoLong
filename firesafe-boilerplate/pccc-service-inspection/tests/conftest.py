"""Fixture dùng chung. Mỗi test chạy trên một CSDL SQLite riêng (file tạm)."""
import itertools
import time

import jwt
import pytest
from fastapi.testclient import TestClient

SECRET = "test-secret"
API = "/api/v1"

ALL_PERMISSIONS = [
    "checklist:read", "checklist:write",
    "self_inspection:read", "self_inspection:write",
    "inspection:read", "inspection:write",
    "finding:read", "finding:write",
]

# (nội dung, là trọng yếu, bắt buộc ảnh minh chứng)
DEFAULT_ITEMS = (
    ("Lối thoát nạn thông thoáng", False, False),
    ("Bình chữa cháy còn hạn kiểm định", True, False),
    ("Có ảnh bảng nội quy PCCC", False, True),
)

_counter = itertools.count(1)


def _token(permissions, secret=SECRET, ttl=3600):
    return jwt.encode(
        {"sub": "1", "roles": ["TEST"], "permissions": list(permissions),
         "exp": int(time.time()) + ttl},
        secret, algorithm="HS256",
    )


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
    return headers(*ALL_PERMISSIONS)


@pytest.fixture()
def make_template(app):
    """Tạo mẫu kiểm tra + tiêu chí trực tiếp trong CSDL."""
    from app.models import InspectionTemplate, InspectionTemplateItem

    def _make(kind="SELF", items=DEFAULT_ITEMS):
        with app.state.session_factory() as db:
            n = next(_counter)
            tpl = InspectionTemplate(code=f"TPL-{n}", name=f"Mẫu {n}",
                                     inspection_kind=kind, version=1, is_active=True)
            db.add(tpl)
            db.flush()
            item_ids = []
            for order, (content, critical, evidence) in enumerate(items, start=1):
                it = InspectionTemplateItem(
                    template_id=tpl.template_id, order_no=order, content=content,
                    is_critical=critical, require_evidence=evidence,
                )
                db.add(it)
                db.flush()
                item_ids.append(it.template_item_id)
            db.commit()
            return {"template_id": tpl.template_id, "item_ids": item_ids}
    return _make


@pytest.fixture()
def make_parent(client, full):
    """Tạo bản ghi cha `inspections`, trả về inspection_id."""
    def _make(kind="SELF", facility_id=1, inspection_date="2026-12-01"):
        r = client.post(f"{API}/inspections", headers=full, json={
            "inspection_kind": kind, "facility_id": facility_id,
            "inspection_date": inspection_date,
        })
        assert r.status_code == 201, r.json()
        return r.json()["data"]["inspection_id"]
    return _make


@pytest.fixture()
def make_self(client, full, make_parent):
    """Tạo cha + phiếu tự kiểm tra, trả về inspection_id (cũng là khóa của phiếu)."""
    def _make(template_id, facility_id=1, code=None):
        iid = make_parent("SELF", facility_id)
        r = client.post(f"{API}/self-inspections", headers=full, json={
            "inspection_id": iid, "code": code or f"TKT-{iid}",
            "template_id": template_id, "inspector_user_id": 7, "period": "2026-Q4",
        })
        assert r.status_code == 201, r.json()
        return iid
    return _make


@pytest.fixture()
def answer(client, full):
    """Ghi kết quả một tiêu chí, trả về response."""
    def _answer(inspection_id, item_id, result, **extra):
        body = {"inspection_id": inspection_id, "template_item_id": item_id,
                "result": result, **extra}
        return client.post(f"{API}/inspection-result-items", headers=full, json=body)
    return _answer


@pytest.fixture()
def answer_all(answer):
    """Trả lời hợp lệ toàn bộ tiêu chí của mẫu mặc định."""
    def _all(iid, tpl):
        i1, i2, i3 = tpl["item_ids"]
        assert answer(iid, i1, "PASS").status_code == 201
        assert answer(iid, i2, "FAIL", finding="Bình hết hạn",
                      remediation_deadline="2026-12-31").status_code == 201
        assert answer(iid, i3, "PASS", evidence_urls=["https://files/a.jpg"]).status_code == 201
    return _all


class FakeNotifier:
    def __init__(self):
        self.calls = []
        self.fail = False

    def notify(self, event, roles, payload):
        if self.fail:
            raise RuntimeError("gửi thông báo lỗi")
        self.calls.append({"event": event, "roles": roles, "payload": payload})


@pytest.fixture()
def notifier():
    from app.services import notifier as module

    fake, old = FakeNotifier(), module.get_notifier()
    module.set_notifier(fake)
    yield fake
    module.set_notifier(old)
