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
    "inspection:read", "inspection:write", "inspection:approve",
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
            for order, spec in enumerate(items, start=1):
                content, critical, evidence = spec[:3]
                code = spec[3] if len(spec) > 3 else None  # mã tiêu chí để đối chiếu
                it = InspectionTemplateItem(
                    template_id=tpl.template_id, order_no=order, content=content,
                    item_code=code, is_critical=critical, require_evidence=evidence,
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
    def _make(template_id, facility_id=1, code=None, inspection_date="2026-12-01"):
        iid = make_parent("SELF", facility_id, inspection_date)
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


# ------------------------------------------------------------------ luồng kế hoạch
@pytest.fixture()
def submitted_self(client, full, make_template, make_self, answer_all):
    """Phiếu tự kiểm tra của cơ sở 5, đã trả lời đủ và đã nộp (SUBMITTED)."""
    tpl = make_template()
    iid = make_self(tpl["template_id"], facility_id=5)
    answer_all(iid, tpl)
    assert client.post(f"{API}/self-inspections/{iid}/submit", headers=full).status_code == 200
    return iid


@pytest.fixture()
def make_plan(client, full):
    """Tạo kế hoạch DRAFT kèm các cơ sở. scheduled=None để bỏ ngày dự kiến."""
    def _make(facility_ids=(1,), scheduled="2026-12-20", with_facilities=True):
        n = next(_counter)
        r = client.post(f"{API}/inspection-plans", headers=full, json={
            "code": f"KH-{n}", "name": f"Kế hoạch {n}", "year": 2026, "quarter": 4, "unit_id": 1})
        assert r.status_code == 201, r.json()
        plan_id = r.json()["data"]["plan_id"]
        pf_ids = []
        for fid in (facility_ids if with_facilities else ()):
            body = {"plan_id": plan_id, "facility_id": fid}
            if scheduled:
                body["scheduled_date"] = scheduled
            r = client.post(f"{API}/inspection-plan-facilities", headers=full, json=body)
            assert r.status_code == 201, r.json()
            pf_ids.append(r.json()["data"]["plan_facility_id"])
        return {"plan_id": plan_id, "pf_ids": pf_ids}
    return _make


@pytest.fixture()
def approved_plan(client, full, make_plan):
    """Kế hoạch đã trình và đã duyệt (APPROVED)."""
    def _make(**kwargs):
        plan = make_plan(**kwargs)
        pid = plan["plan_id"]
        assert client.post(f"{API}/inspection-plans/{pid}/submit", headers=full).status_code == 200
        assert client.post(f"{API}/inspection-plans/{pid}/approve", headers=full).status_code == 200
        return plan
    return _make


# ------------------------------------------------------------ luồng kiểm tra Công an
@pytest.fixture()
def make_official(client, full, make_parent):
    """Tạo cha OFFICIAL + cuộc kiểm tra (PLANNED). Trả về inspection_id."""
    def _make(plan=None, pf_index=0, template_id=None, facility_id=1):
        iid = make_parent("OFFICIAL", facility_id)
        body = {"inspection_id": iid, "code": f"KT-{iid}", "inspection_type": "PLANNED",
                "lead_inspector_id": 5, "management_unit_id": 1}
        if plan:
            body["plan_id"] = plan["plan_id"]
            body["plan_facility_id"] = plan["pf_ids"][pf_index]
        if template_id:
            body["template_id"] = template_id
        r = client.post(f"{API}/official-inspections", headers=full, json=body)
        assert r.status_code == 201, r.json()
        return iid
    return _make


@pytest.fixture()
def add_member(client, full):
    def _add(iid, user_id, role="MEMBER"):
        return client.post(f"{API}/inspection-team-members", headers=full, json={
            "official_inspection_id": iid, "user_id": user_id, "role": role})
    return _add


# --------------------------------------------- đối chiếu, dự thảo và ký biên bản (UC06.05-06.09)
# (nội dung, trọng yếu, cần ảnh, mã tiêu chí) - cùng mã ở mẫu tự kiểm tra và mẫu Công an
COMPARE_ITEMS = (
    ("Lối thoát nạn thông thoáng", False, False, "C1"),
    ("Bình chữa cháy còn hạn kiểm định", True, False, "C2"),
    ("Có bảng nội quy PCCC", False, False, "C3"),
)


@pytest.fixture()
def make_submitted_self(client, full, make_template, make_self, answer):
    """Phiếu tự kiểm tra đã trả lời đủ (và đã nộp nếu submit=True). Trả về inspection_id."""
    def _make(facility_id=1, results=("PASS", "PASS", "PASS"), items=COMPARE_ITEMS,
              inspection_date="2026-12-01", submit=True):
        tpl = make_template(kind="SELF", items=items)
        iid = make_self(tpl["template_id"], facility_id=facility_id,
                        inspection_date=inspection_date)
        for item_id, result in zip(tpl["item_ids"], results):
            extra = ({"finding": "Cơ sở tự phát hiện", "remediation_deadline": "2027-01-31"}
                     if result == "FAIL" else {})
            assert answer(iid, item_id, result, **extra).status_code == 201
        if submit:
            r = client.post(f"{API}/self-inspections/{iid}/submit", headers=full)
            assert r.status_code == 200, r.json()
        return iid
    return _make


@pytest.fixture()
def make_completed_official(client, full, make_template, make_official, add_member, answer):
    """Cuộc kiểm tra của Công an đã COMPLETED (không thuộc kế hoạch). Trả về {"iid", "tpl"}."""
    def _make(facility_id=1, results=("PASS", "FAIL", "PASS"), items=COMPARE_ITEMS,
              overall="FAIL"):
        tpl = make_template(kind="OFFICIAL", items=items)
        iid = make_official(template_id=tpl["template_id"], facility_id=facility_id)
        assert add_member(iid, 5, "LEADER").status_code == 201
        assert add_member(iid, 6, "MEMBER").status_code == 201
        r = client.post(f"{API}/official-inspections/{iid}/start", headers=full)
        assert r.status_code == 200, r.json()
        for item_id, result in zip(tpl["item_ids"], results):
            extra = ({"finding": "Thiếu thiết bị", "recommendation": "Bổ sung ngay"}
                     if result == "FAIL" else {})
            assert answer(iid, item_id, result, **extra).status_code == 201
        r = client.post(f"{API}/official-inspections/{iid}/complete", headers=full,
                        json={"overall_result": overall})
        assert r.status_code == 200, r.json()
        return {"iid": iid, "tpl": tpl}
    return _make
