"""Luồng 1 – nhánh feature/inspection-flow-plan.  Chạy: pytest -m flow_plan -v

(a) Cơ sở nộp phiếu tự kiểm tra -> Công an tiếp nhận            (UC05)
(b) Công an lập kế hoạch -> trình -> lãnh đạo duyệt hoặc hủy     (UC06)
"""
import pytest

from .conftest import API

pytestmark = pytest.mark.flow_plan


def err(resp):
    return resp.json()["error"]


def plan_url(pid, action=""):
    return f"{API}/inspection-plans/{pid}{action}"


def get_plan(client, full, pid):
    return client.get(plan_url(pid), headers=full).json()["data"]


def submit(client, full, pid):
    return client.post(plan_url(pid, "/submit"), headers=full)


def approve(client, full, pid):
    return client.post(plan_url(pid, "/approve"), headers=full)


def cancel(client, full, pid, reason="Thiếu nhân lực"):
    return client.post(plan_url(pid, "/cancel"), headers=full, json={"reason": reason})


# ===== (a) Tiếp nhận phiếu tự kiểm tra =======================================
def test_receive_success(client, full, notifier, submitted_self):
    r = client.post(f"{API}/self-inspections/{submitted_self}/receive", headers=full)
    assert r.status_code == 200, r.json()
    data = r.json()["data"]
    assert data["inspection"]["status"] == "RECEIVED"
    assert data["received_by"] == 1          # lấy từ claim sub của token
    assert data["received_at"] is not None

    call = notifier.calls[-1]
    assert call["event"] == "SELF_INSPECTION_RECEIVED"
    assert call["roles"] == ["FACILITY_OWNER"]
    assert call["payload"]["facility_id"] == 5


def test_receive_draft_is_invalid_transition(client, full, make_template, make_self):
    iid = make_self(make_template()["template_id"])
    r = client.post(f"{API}/self-inspections/{iid}/receive", headers=full)
    assert r.status_code == 409
    assert err(r)["code"] == "INVALID_TRANSITION"


def test_receive_twice_is_invalid_transition(client, full, submitted_self):
    url = f"{API}/self-inspections/{submitted_self}/receive"
    assert client.post(url, headers=full).status_code == 200
    r = client.post(url, headers=full)
    assert r.status_code == 409
    assert err(r)["code"] == "INVALID_TRANSITION"


def test_facility_owner_cannot_receive(client, headers, submitted_self):
    owner = headers("self_inspection:read", "self_inspection:write")
    r = client.post(f"{API}/self-inspections/{submitted_self}/receive", headers=owner)
    assert r.status_code == 403


def test_received_form_stays_locked(client, full, submitted_self):
    client.post(f"{API}/self-inspections/{submitted_self}/receive", headers=full)
    r = client.put(f"{API}/self-inspections/{submitted_self}", headers=full, json={"note": "sửa"})
    assert r.status_code == 409
    assert err(r)["code"] == "INSPECTION_LOCKED"


def test_receive_unknown_form(client, full):
    assert client.post(f"{API}/self-inspections/9999/receive", headers=full).status_code == 404


def test_list_received_forms(client, full, submitted_self):
    client.post(f"{API}/self-inspections/{submitted_self}/receive", headers=full)
    r = client.get(f"{API}/self-inspections?status=RECEIVED", headers=full)
    assert r.json()["meta"]["total"] == 1


# ===== (b) Lập kế hoạch ======================================================
def test_plan_created_as_draft(make_plan, client, full):
    plan = get_plan(client, full, make_plan()["plan_id"])
    assert plan["status"] == "DRAFT"
    assert plan["approved_by"] is None and plan["submitted_at"] is None
    assert len(plan["facilities"]) == 1


def test_plan_status_cannot_be_set_on_create(client, full):
    r = client.post(f"{API}/inspection-plans", headers=full, json={
        "code": "KH-X", "name": "X", "year": 2026, "unit_id": 1, "status": "APPROVED"})
    assert r.status_code == 400
    assert "status" in err(r)["details"]


def test_plan_status_cannot_be_edited_directly(client, full, make_plan):
    r = client.put(plan_url(make_plan()["plan_id"]), headers=full, json={"status": "APPROVED"})
    assert r.status_code == 400
    assert "status" in err(r)["details"]


def test_draft_plan_is_editable_and_deletable(client, full, make_plan):
    pid = make_plan()["plan_id"]
    assert client.put(plan_url(pid), headers=full, json={"name": "Tên mới"}).status_code == 200
    assert client.delete(plan_url(pid), headers=full).status_code == 200


def test_plan_quarter_must_be_1_to_4(client, full):
    r = client.post(f"{API}/inspection-plans", headers=full, json={
        "code": "KH-Q", "name": "Q", "year": 2026, "quarter": 5, "unit_id": 1})
    assert r.status_code == 400
    assert "quarter" in err(r)["details"]


# ===== (b) Trình ============================================================
def test_submit_plan_success(client, full, notifier, make_plan):
    pid = make_plan()["plan_id"]
    r = submit(client, full, pid)
    assert r.status_code == 200, r.json()
    data = r.json()["data"]
    assert data["status"] == "PENDING_APPROVAL"
    assert data["submitted_at"] is not None
    assert notifier.calls[-1]["event"] == "PLAN_SUBMITTED"
    assert notifier.calls[-1]["roles"] == ["MANAGER"]


def test_submit_plan_needs_a_facility(client, full, make_plan):
    pid = make_plan(with_facilities=False)["plan_id"]
    r = submit(client, full, pid)
    assert r.status_code == 400
    assert "facilities" in err(r)["details"]
    assert get_plan(client, full, pid)["status"] == "DRAFT"


def test_submit_plan_needs_scheduled_dates(client, full, make_plan):
    plan = make_plan(scheduled=None)
    r = submit(client, full, plan["plan_id"])
    assert r.status_code == 400
    assert err(r)["details"]["missing_scheduled_date_plan_facility_ids"] == plan["pf_ids"]


def test_submit_plan_twice_is_invalid_transition(client, full, make_plan):
    pid = make_plan()["plan_id"]
    assert submit(client, full, pid).status_code == 200
    r = submit(client, full, pid)
    assert r.status_code == 409
    assert err(r)["code"] == "INVALID_TRANSITION"


def test_submit_plan_needs_write_permission(client, headers, make_plan):
    r = submit(client, headers("inspection:read"), make_plan()["plan_id"])
    assert r.status_code == 403


def test_plan_is_locked_after_submit(client, full, make_plan):
    pid = make_plan()["plan_id"]
    submit(client, full, pid)

    r = client.put(plan_url(pid), headers=full, json={"name": "sửa"})
    assert r.status_code == 409 and err(r)["code"] == "INSPECTION_LOCKED"

    r = client.post(f"{API}/inspection-plan-facilities", headers=full,
                    json={"plan_id": pid, "facility_id": 2, "scheduled_date": "2026-12-21"})
    assert r.status_code == 409 and err(r)["code"] == "INSPECTION_LOCKED"

    pf_id = get_plan(client, full, pid)["facilities"][0]["plan_facility_id"]
    r = client.delete(f"{API}/inspection-plan-facilities/{pf_id}", headers=full)
    assert r.status_code == 409 and err(r)["code"] == "INSPECTION_LOCKED"

    r = client.delete(plan_url(pid), headers=full)
    assert r.status_code == 409 and err(r)["code"] == "INSPECTION_LOCKED"


def test_list_plans_by_status(client, full, make_plan):
    pid = make_plan()["plan_id"]
    submit(client, full, pid)
    make_plan()
    r = client.get(f"{API}/inspection-plans?status=PENDING_APPROVAL", headers=full)
    assert [d["plan_id"] for d in r.json()["data"]] == [pid]


# ===== (b) Duyệt =============================================================
def test_approve_plan_success(client, full, notifier, make_plan):
    pid = make_plan()["plan_id"]
    submit(client, full, pid)
    r = approve(client, full, pid)
    assert r.status_code == 200, r.json()
    data = r.json()["data"]
    assert data["status"] == "APPROVED"
    assert data["approved_by"] == 1
    assert data["approved_at"] is not None
    assert notifier.calls[-1]["event"] == "PLAN_APPROVED"
    assert notifier.calls[-1]["roles"] == ["INSPECTOR"]


def test_approve_draft_is_invalid_transition(client, full, make_plan):
    r = approve(client, full, make_plan()["plan_id"])
    assert r.status_code == 409
    assert err(r)["code"] == "INVALID_TRANSITION"


def test_approve_needs_approve_permission(client, full, headers, make_plan):
    pid = make_plan()["plan_id"]
    submit(client, full, pid)
    inspector = headers("inspection:read", "inspection:write")
    assert approve(client, inspector, pid).status_code == 403
    assert get_plan(client, full, pid)["status"] == "PENDING_APPROVAL"


def test_approve_twice_is_invalid_transition(client, full, make_plan):
    pid = make_plan()["plan_id"]
    submit(client, full, pid)
    approve(client, full, pid)
    assert approve(client, full, pid).status_code == 409


def test_approved_plan_is_locked(client, full, make_plan):
    pid = make_plan()["plan_id"]
    submit(client, full, pid)
    approve(client, full, pid)
    r = client.put(plan_url(pid), headers=full, json={"name": "sửa"})
    assert r.status_code == 409 and err(r)["code"] == "INSPECTION_LOCKED"


# ===== (b) Hủy ===============================================================
def test_cancel_pending_plan(client, full, notifier, make_plan):
    pid = make_plan(facility_ids=(1, 2))["plan_id"]
    submit(client, full, pid)
    r = cancel(client, full, pid, "Thiếu nhân lực")
    assert r.status_code == 200, r.json()
    data = r.json()["data"]
    assert data["status"] == "CANCELLED"
    assert data["cancel_reason"] == "Thiếu nhân lực"
    assert data["cancelled_by"] == 1 and data["cancelled_at"] is not None
    assert [f["status"] for f in data["facilities"]] == ["CANCELLED", "CANCELLED"]
    assert notifier.calls[-1]["event"] == "PLAN_CANCELLED"


def test_cancel_draft_plan(client, full, make_plan):
    pid = make_plan()["plan_id"]
    assert cancel(client, full, pid).status_code == 200


def test_cancel_approved_plan(client, full, approved_plan):
    pid = approved_plan()["plan_id"]
    r = cancel(client, full, pid)
    assert r.status_code == 200
    assert r.json()["data"]["status"] == "CANCELLED"


def test_cancel_requires_reason(client, full, make_plan):
    pid = make_plan()["plan_id"]
    r = client.post(plan_url(pid, "/cancel"), headers=full, json={})
    assert r.status_code == 400 and "reason" in err(r)["details"]
    r = client.post(plan_url(pid, "/cancel"), headers=full, json={"reason": "   "})
    assert r.status_code == 400 and "reason" in err(r)["details"]
    assert get_plan(client, full, pid)["status"] == "DRAFT"


def test_cancel_needs_approve_permission(client, headers, make_plan):
    inspector = headers("inspection:read", "inspection:write")
    r = client.post(plan_url(make_plan()["plan_id"], "/cancel"), headers=inspector,
                    json={"reason": "x"})
    assert r.status_code == 403


def test_cancelled_plan_cannot_continue(client, full, make_plan):
    pid = make_plan()["plan_id"]
    submit(client, full, pid)
    cancel(client, full, pid)
    for r in (cancel(client, full, pid), approve(client, full, pid), submit(client, full, pid)):
        assert r.status_code == 409
        assert err(r)["code"] == "INVALID_TRANSITION"
