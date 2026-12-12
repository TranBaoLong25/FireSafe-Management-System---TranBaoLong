"""Luồng 2 – nhánh feature/inspection-flow-official.  Chạy: pytest -m flow_official -v

Công an kiểm tra: lập cuộc kiểm tra -> ghi thành viên đoàn -> bắt đầu -> ghi kết quả
từng mục -> kết thúc -> lập biên bản -> ký -> gửi.   (UC06)
"""
import pytest

from .conftest import API

pytestmark = pytest.mark.flow_official

TWO_ITEMS = (("Mục A", False, False), ("Mục B", True, False))


def err(resp):
    return resp.json()["error"]


def url(iid, action=""):
    return f"{API}/official-inspections/{iid}{action}"


def act(client, headers, iid, action, **body):
    return client.post(url(iid, action), headers=headers, json=body or None)


def parent_status(client, full, iid):
    return client.get(f"{API}/inspections/{iid}", headers=full).json()["data"]["status"]


def plan_data(client, full, pid):
    return client.get(f"{API}/inspection-plans/{pid}", headers=full).json()["data"]


@pytest.fixture()
def setup(make_template, approved_plan, make_official):
    """Kế hoạch đã duyệt (1 cơ sở) + cuộc kiểm tra PLANNED dùng mẫu 2 mục."""
    tpl = make_template(kind="OFFICIAL", items=TWO_ITEMS)
    plan = approved_plan()
    iid = make_official(plan, template_id=tpl["template_id"])
    return {"tpl": tpl, "plan": plan, "iid": iid}


@pytest.fixture()
def started(client, full, setup, add_member):
    add_member(setup["iid"], 5, "LEADER")
    assert act(client, full, setup["iid"], "/start").status_code == 200
    return setup


@pytest.fixture()
def completed(client, full, started, answer):
    iid = started["iid"]
    for item_id in started["tpl"]["item_ids"]:
        assert answer(iid, item_id, "PASS").status_code == 201
    r = act(client, full, iid, "/complete", overall_result="PASS")
    assert r.status_code == 200, r.json()
    return started


# ===== Lập cuộc kiểm tra =====================================================
def test_create_sets_planned_and_assigns_facility(client, full, setup):
    assert parent_status(client, full, setup["iid"]) == "PLANNED"
    pf = client.get(f"{API}/inspection-plan-facilities/{setup['plan']['pf_ids'][0]}",
                    headers=full).json()["data"]
    assert pf["status"] == "ASSIGNED"


def test_create_requires_approved_plan(client, full, make_plan, make_parent):
    plan = make_plan()  # còn DRAFT
    iid = make_parent("OFFICIAL")
    r = client.post(f"{API}/official-inspections", headers=full, json={
        "inspection_id": iid, "code": "KT-X", "inspection_type": "PLANNED",
        "plan_id": plan["plan_id"], "plan_facility_id": plan["pf_ids"][0],
        "lead_inspector_id": 5, "management_unit_id": 1})
    assert r.status_code == 400
    assert "plan_id" in err(r)["details"]


def test_create_rejects_already_assigned_facility(client, full, approved_plan, make_official,
                                                  make_parent):
    plan = approved_plan()
    make_official(plan)
    iid = make_parent("OFFICIAL")
    r = client.post(f"{API}/official-inspections", headers=full, json={
        "inspection_id": iid, "code": "KT-Y", "inspection_type": "PLANNED",
        "plan_id": plan["plan_id"], "plan_facility_id": plan["pf_ids"][0],
        "lead_inspector_id": 5, "management_unit_id": 1})
    assert r.status_code == 400
    assert "plan_facility_id" in err(r)["details"]


def test_create_rejects_self_template(client, full, make_template, make_parent):
    tpl = make_template(kind="SELF")
    iid = make_parent("OFFICIAL")
    r = client.post(f"{API}/official-inspections", headers=full, json={
        "inspection_id": iid, "code": "KT-Z", "inspection_type": "UNEXPECTED",
        "template_id": tpl["template_id"], "lead_inspector_id": 5, "management_unit_id": 1})
    assert r.status_code == 400
    assert "template_id" in err(r)["details"]


def test_create_without_plan_for_unexpected_inspection(client, full, make_official):
    iid = make_official()
    assert parent_status(client, full, iid) == "PLANNED"


def test_times_are_not_writable(client, full, make_parent):
    iid = make_parent("OFFICIAL")
    r = client.post(f"{API}/official-inspections", headers=full, json={
        "inspection_id": iid, "code": "KT-T", "inspection_type": "UNEXPECTED",
        "lead_inspector_id": 5, "management_unit_id": 1,
        "start_time": "2026-12-01T08:00:00"})
    assert r.status_code == 400
    assert "start_time" in err(r)["details"]


def test_status_cannot_be_changed_directly(client, full, setup):
    r = client.put(f"{API}/inspections/{setup['iid']}", headers=full, json={"status": "COMPLETED"})
    assert r.status_code == 400
    assert "status" in err(r)["details"]


# ===== Thành viên đoàn =======================================================
def test_only_one_leader(client, full, setup, add_member):
    iid = setup["iid"]
    assert add_member(iid, 5, "LEADER").status_code == 201
    r = add_member(iid, 6, "LEADER")
    assert r.status_code == 400 and "role" in err(r)["details"]

    member = add_member(iid, 7, "MEMBER").json()["data"]["team_member_id"]
    r = client.put(f"{API}/inspection-team-members/{member}", headers=full, json={"role": "LEADER"})
    assert r.status_code == 400 and "role" in err(r)["details"]


def test_same_user_cannot_join_twice(setup, add_member):
    assert add_member(setup["iid"], 5, "LEADER").status_code == 201
    assert add_member(setup["iid"], 5, "MEMBER").status_code == 409


def test_secretary_and_members_allowed(setup, add_member):
    iid = setup["iid"]
    assert add_member(iid, 5, "LEADER").status_code == 201
    assert add_member(iid, 6, "MEMBER").status_code == 201
    assert add_member(iid, 7, "SECRETARY").status_code == 201


# ===== Bắt đầu ===============================================================
def test_start_requires_a_leader(client, full, setup, add_member):
    iid = setup["iid"]
    r = act(client, full, iid, "/start")
    assert r.status_code == 400 and "team_members" in err(r)["details"]

    add_member(iid, 6, "MEMBER")  # chỉ có thành viên, chưa có trưởng đoàn
    assert act(client, full, iid, "/start").status_code == 400
    assert parent_status(client, full, iid) == "PLANNED"


def test_start_success(client, full, setup, add_member):
    iid = setup["iid"]
    add_member(iid, 5, "LEADER")
    r = act(client, full, iid, "/start")
    assert r.status_code == 200, r.json()
    data = r.json()["data"]
    assert data["inspection"]["status"] == "IN_PROGRESS"
    assert data["start_time"] is not None
    assert plan_data(client, full, setup["plan"]["plan_id"])["status"] == "IN_PROGRESS"


def test_start_twice_is_invalid_transition(client, full, started):
    r = act(client, full, started["iid"], "/start")
    assert r.status_code == 409 and err(r)["code"] == "INVALID_TRANSITION"


def test_start_needs_write_permission(client, headers, setup, add_member):
    add_member(setup["iid"], 5, "LEADER")
    assert act(client, headers("inspection:read"), setup["iid"], "/start").status_code == 403


# ===== Ghi kết quả từng mục ==================================================
def test_results_are_locked_before_start(setup, answer):
    r = answer(setup["iid"], setup["tpl"]["item_ids"][0], "PASS")
    assert r.status_code == 409 and err(r)["code"] == "INSPECTION_LOCKED"


def test_results_can_be_recorded_while_in_progress(client, full, started, answer):
    iid, items = started["iid"], started["tpl"]["item_ids"]
    r = answer(iid, items[0], "PASS")
    assert r.status_code == 201
    rid = r.json()["data"]["result_item_id"]
    r = answer(iid, items[1], "FAIL", finding="Thiếu bình chữa cháy")
    assert r.status_code == 201

    r = client.put(f"{API}/inspection-result-items/{rid}", headers=full, json={"result": "NOT_APPLICABLE"})
    assert r.status_code == 200


def test_result_item_must_belong_to_inspection_template(started, answer, make_template):
    other = make_template(kind="OFFICIAL", items=TWO_ITEMS)
    r = answer(started["iid"], other["item_ids"][0], "PASS")
    assert r.status_code == 400
    assert "template_item_id" in err(r)["details"]


def test_results_locked_after_complete(client, full, completed, answer):
    iid = completed["iid"]
    rid = client.get(f"{API}/inspection-result-items?inspection_id={iid}",
                     headers=full).json()["data"][0]["result_item_id"]
    r = client.put(f"{API}/inspection-result-items/{rid}", headers=full, json={"result": "FAIL"})
    assert r.status_code == 409 and err(r)["code"] == "INSPECTION_LOCKED"
    r = client.delete(f"{API}/inspection-result-items/{rid}", headers=full)
    assert r.status_code == 409 and err(r)["code"] == "INSPECTION_LOCKED"


# ===== Kết thúc ==============================================================
def test_complete_requires_all_items(client, full, started, answer):
    iid, items = started["iid"], started["tpl"]["item_ids"]
    answer(iid, items[0], "PASS")
    r = act(client, full, iid, "/complete", overall_result="PASS")
    assert r.status_code == 400
    assert err(r)["details"]["missing_template_item_ids"] == [items[1]]
    assert parent_status(client, full, iid) == "IN_PROGRESS"


def test_complete_success(client, full, notifier, started, answer):
    iid = started["iid"]
    for item_id in started["tpl"]["item_ids"]:
        answer(iid, item_id, "PASS")
    r = act(client, full, iid, "/complete", overall_result="FAIL")
    assert r.status_code == 200, r.json()
    data = r.json()["data"]
    assert data["inspection"]["status"] == "COMPLETED"
    assert data["inspection"]["overall_result"] == "FAIL"
    assert data["end_time"] is not None

    pf = client.get(f"{API}/inspection-plan-facilities/{started['plan']['pf_ids'][0]}",
                    headers=full).json()["data"]
    assert pf["status"] == "INSPECTED"
    assert plan_data(client, full, started["plan"]["plan_id"])["status"] == "COMPLETED"

    call = notifier.calls[-1]
    assert call["event"] == "INSPECTION_COMPLETED" and call["roles"] == ["MANAGER"]
    assert call["payload"]["facility_id"] == 1


def test_complete_before_start_is_invalid_transition(client, full, setup):
    r = act(client, full, setup["iid"], "/complete", overall_result="PASS")
    assert r.status_code == 409 and err(r)["code"] == "INVALID_TRANSITION"


def test_complete_requires_valid_overall_result(client, full, started):
    r = client.post(url(started["iid"], "/complete"), headers=full, json={})
    assert r.status_code == 400 and "overall_result" in err(r)["details"]
    r = act(client, full, started["iid"], "/complete", overall_result="MAYBE")
    assert r.status_code == 400 and "overall_result" in err(r)["details"]


def test_members_can_be_added_after_complete(completed, add_member):
    assert add_member(completed["iid"], 9, "MEMBER").status_code == 201


def test_completed_inspection_is_locked(client, full, completed):
    r = client.put(url(completed["iid"]), headers=full, json={"code": "KT-SUA"})
    assert r.status_code == 409 and err(r)["code"] == "INSPECTION_LOCKED"


# ===== Hủy ===================================================================
def test_cancel_planned_inspection(client, full, setup):
    r = act(client, full, setup["iid"], "/cancel", reason="Cơ sở đóng cửa")
    assert r.status_code == 200, r.json()
    data = r.json()["data"]
    assert data["inspection"]["status"] == "CANCELLED"
    assert data["cancel_reason"] == "Cơ sở đóng cửa"
    pf = client.get(f"{API}/inspection-plan-facilities/{setup['plan']['pf_ids'][0]}",
                    headers=full).json()["data"]
    assert pf["status"] == "CANCELLED"


def test_cancel_in_progress_completes_plan_when_nothing_left(client, full, started):
    r = act(client, full, started["iid"], "/cancel", reason="Dừng kiểm tra")
    assert r.status_code == 200
    assert plan_data(client, full, started["plan"]["plan_id"])["status"] == "COMPLETED"


def test_cancel_requires_reason_and_permission(client, full, headers, setup):
    r = client.post(url(setup["iid"], "/cancel"), headers=full, json={})
    assert r.status_code == 400 and "reason" in err(r)["details"]
    r = act(client, headers("inspection:read", "inspection:write"), setup["iid"], "/cancel", reason="x")
    assert r.status_code == 403


def test_cancel_completed_is_invalid_transition(client, full, completed):
    r = act(client, full, completed["iid"], "/cancel", reason="x")
    assert r.status_code == 409 and err(r)["code"] == "INVALID_TRANSITION"


def test_cancel_plan_cancels_planned_inspection(client, full, setup):
    pid = setup["plan"]["plan_id"]
    r = client.post(f"{API}/inspection-plans/{pid}/cancel", headers=full, json={"reason": "Hủy kế hoạch"})
    assert r.status_code == 200
    assert parent_status(client, full, setup["iid"]) == "CANCELLED"


def test_cancel_plan_blocked_when_inspection_in_progress(client, full, started):
    pid = started["plan"]["plan_id"]
    r = client.post(f"{API}/inspection-plans/{pid}/cancel", headers=full, json={"reason": "x"})
    assert r.status_code == 409 and err(r)["code"] == "INVALID_TRANSITION"


# ===== Biên bản: lập, ký, gửi ===============================================
def report_body(iid, no="BB-001"):
    return {"official_inspection_id": iid, "report_no": no, "report_date": "2026-12-20",
            "conclusion": "Đạt yêu cầu"}


def test_report_only_after_complete(client, full, started):
    r = client.post(f"{API}/inspection-reports", headers=full, json=report_body(started["iid"]))
    assert r.status_code == 400
    assert "official_inspection_id" in err(r)["details"]


def test_report_status_and_signature_not_writable(client, full, completed):
    body = {**report_body(completed["iid"]), "status": "SIGNED", "signed_file_url": "http://x"}
    r = client.post(f"{API}/inspection-reports", headers=full, json=body)
    assert r.status_code == 400
    assert {"status", "signed_file_url"} <= set(err(r)["details"])


def test_one_report_per_inspection(client, full, completed):
    iid = completed["iid"]
    assert client.post(f"{API}/inspection-reports", headers=full, json=report_body(iid)).status_code == 201
    r = client.post(f"{API}/inspection-reports", headers=full, json=report_body(iid, "BB-002"))
    assert r.status_code == 409


@pytest.fixture()
def report(client, full, completed):
    r = client.post(f"{API}/inspection-reports", headers=full, json=report_body(completed["iid"]))
    assert r.status_code == 201
    assert r.json()["data"]["status"] == "DRAFT"
    return r.json()["data"]["inspection_report_id"]


def rurl(rid, action=""):
    return f"{API}/inspection-reports/{rid}{action}"


def test_sign_report_success(client, full, report):
    r = client.post(rurl(report, "/sign"), headers=full, json={
        "signed_file_url": "https://files/bien-ban-001.pdf",
        "facility_representative": "Nguyễn Văn A"})
    assert r.status_code == 200, r.json()
    data = r.json()["data"]
    assert data["status"] == "SIGNED"
    assert data["signed_file_url"] == "https://files/bien-ban-001.pdf"
    assert data["facility_representative"] == "Nguyễn Văn A"
    assert data["signed_by"] == 1 and data["signed_at"] is not None


def test_sign_requires_signed_file(client, full, report):
    for body in ({}, {"signed_file_url": "   "}):
        r = client.post(rurl(report, "/sign"), headers=full, json=body)
        assert r.status_code == 400 and "signed_file_url" in err(r)["details"]


def test_sign_twice_is_invalid_transition(client, full, report):
    body = {"signed_file_url": "https://files/a.pdf"}
    client.post(rurl(report, "/sign"), headers=full, json=body)
    r = client.post(rurl(report, "/sign"), headers=full, json=body)
    assert r.status_code == 409 and err(r)["code"] == "INVALID_TRANSITION"


def test_signed_report_is_locked(client, full, report):
    client.post(rurl(report, "/sign"), headers=full, json={"signed_file_url": "https://files/a.pdf"})
    r = client.put(rurl(report), headers=full, json={"conclusion": "sửa"})
    assert r.status_code == 409 and err(r)["code"] == "INSPECTION_LOCKED"
    r = client.delete(rurl(report), headers=full)
    assert r.status_code == 409 and err(r)["code"] == "INSPECTION_LOCKED"


def test_draft_report_is_editable(client, full, report):
    r = client.put(rurl(report), headers=full, json={"conclusion": "Kết luận mới"})
    assert r.status_code == 200 and r.json()["data"]["conclusion"] == "Kết luận mới"


def test_send_report(client, full, notifier, report):
    r = client.post(rurl(report, "/send"), headers=full)
    assert r.status_code == 409 and err(r)["code"] == "INVALID_TRANSITION"  # chưa ký

    client.post(rurl(report, "/sign"), headers=full, json={"signed_file_url": "https://files/a.pdf"})
    r = client.post(rurl(report, "/send"), headers=full)
    assert r.status_code == 200 and r.json()["data"]["status"] == "SENT"
    call = notifier.calls[-1]
    assert call["event"] == "REPORT_SENT" and call["roles"] == ["FACILITY_OWNER"]
    assert call["payload"]["facility_id"] == 1

    assert client.post(rurl(report, "/send"), headers=full).status_code == 409


def test_sign_and_send_need_write_permission(client, headers, report):
    read_only = headers("inspection:read")
    assert client.post(rurl(report, "/sign"), headers=read_only,
                       json={"signed_file_url": "https://files/a.pdf"}).status_code == 403
    assert client.post(rurl(report, "/send"), headers=read_only).status_code == 403
