"""Quy tắc nghiệp vụ tự kiểm tra – nhánh feature/inspection-self-rules.
Chạy: pytest -m rules -v

Mẫu mặc định gồm 3 tiêu chí: [0] thường, [1] trọng yếu, [2] bắt buộc ảnh minh chứng.
"""
import pytest

from .conftest import API, DEFAULT_ITEMS

pytestmark = pytest.mark.rules

PLAIN_ITEMS = (("Tiêu chí A", False, False), ("Tiêu chí B", False, False), ("Tiêu chí C", False, False))


def err(resp):
    return resp.json()["error"]


# ===== 1. Mỗi mục chọn Đạt / Không đạt / Không áp dụng =====================
@pytest.mark.parametrize("result, extra", [
    ("PASS", {}),
    ("NOT_APPLICABLE", {}),
    ("FAIL", {"finding": "Lối thoát nạn bị chặn", "remediation_deadline": "2026-12-31"}),
])
def test_each_item_accepts_three_results(make_template, make_self, answer, result, extra):
    tpl = make_template(items=PLAIN_ITEMS)
    iid = make_self(tpl["template_id"])
    r = answer(iid, tpl["item_ids"][0], result, **extra)
    assert r.status_code == 201, r.json()
    assert r.json()["data"]["result"] == result


def test_rejects_unknown_result(make_template, make_self, answer):
    tpl = make_template(items=PLAIN_ITEMS)
    iid = make_self(tpl["template_id"])
    assert answer(iid, tpl["item_ids"][0], "DAT").status_code == 400


# ===== 2. Mục không đạt bắt buộc ghi chú + thời hạn khắc phục ===============
def test_fail_requires_finding(make_template, make_self, answer):
    tpl = make_template(items=PLAIN_ITEMS)
    iid = make_self(tpl["template_id"])
    r = answer(iid, tpl["item_ids"][0], "FAIL", remediation_deadline="2026-12-31")
    assert r.status_code == 400
    assert "finding" in err(r)["details"]
    assert "remediation_deadline" not in err(r)["details"]


def test_fail_requires_deadline(make_template, make_self, answer):
    tpl = make_template(items=PLAIN_ITEMS)
    iid = make_self(tpl["template_id"])
    r = answer(iid, tpl["item_ids"][0], "FAIL", finding="Bình hết hạn")
    assert r.status_code == 400
    assert "remediation_deadline" in err(r)["details"]
    assert "finding" not in err(r)["details"]


def test_fail_with_blank_finding_rejected(make_template, make_self, answer):
    tpl = make_template(items=PLAIN_ITEMS)
    iid = make_self(tpl["template_id"])
    r = answer(iid, tpl["item_ids"][0], "FAIL", finding="   ",
               remediation_deadline="2026-12-31")
    assert r.status_code == 400
    assert "finding" in err(r)["details"]


def test_fail_missing_both_reports_both(make_template, make_self, answer):
    tpl = make_template(items=PLAIN_ITEMS)
    iid = make_self(tpl["template_id"])
    r = answer(iid, tpl["item_ids"][0], "FAIL")
    assert {"finding", "remediation_deadline"} <= set(err(r)["details"])


def test_fail_with_finding_and_deadline_saved(make_template, make_self, answer):
    tpl = make_template(items=PLAIN_ITEMS)
    iid = make_self(tpl["template_id"])
    r = answer(iid, tpl["item_ids"][0], "FAIL", finding="Bình hết hạn",
               remediation_deadline="2026-12-31")
    data = r.json()["data"]
    assert data["finding"] == "Bình hết hạn"
    assert data["remediation_deadline"] == "2026-12-31"


def test_pass_does_not_need_finding_or_deadline(make_template, make_self, answer):
    tpl = make_template(items=PLAIN_ITEMS)
    iid = make_self(tpl["template_id"])
    assert answer(iid, tpl["item_ids"][0], "PASS").status_code == 201


def test_update_to_fail_enforces_rule(client, full, make_template, make_self, answer):
    tpl = make_template(items=PLAIN_ITEMS)
    iid = make_self(tpl["template_id"])
    rid = answer(iid, tpl["item_ids"][0], "PASS").json()["data"]["result_item_id"]
    r = client.put(f"{API}/inspection-result-items/{rid}", headers=full, json={"result": "FAIL"})
    assert r.status_code == 400
    assert {"finding", "remediation_deadline"} <= set(err(r)["details"])


# ===== 3. Mục yêu cầu thì bắt buộc có ảnh minh chứng =======================
def test_required_evidence_missing(make_template, make_self, answer):
    tpl = make_template(items=DEFAULT_ITEMS)
    iid = make_self(tpl["template_id"])
    r = answer(iid, tpl["item_ids"][2], "PASS")
    assert r.status_code == 400
    assert "evidence_urls" in err(r)["details"]


def test_required_evidence_empty_list_rejected(make_template, make_self, answer):
    tpl = make_template(items=DEFAULT_ITEMS)
    iid = make_self(tpl["template_id"])
    r = answer(iid, tpl["item_ids"][2], "PASS", evidence_urls=[])
    assert r.status_code == 400
    assert "evidence_urls" in err(r)["details"]


def test_required_evidence_provided(make_template, make_self, answer):
    tpl = make_template(items=DEFAULT_ITEMS)
    iid = make_self(tpl["template_id"])
    r = answer(iid, tpl["item_ids"][2], "PASS", evidence_urls=["https://files/a.jpg"])
    assert r.status_code == 201


def test_required_evidence_also_applies_to_fail(make_template, make_self, answer):
    tpl = make_template(items=DEFAULT_ITEMS)
    iid = make_self(tpl["template_id"])
    r = answer(iid, tpl["item_ids"][2], "FAIL", finding="Thiếu bảng",
               remediation_deadline="2026-12-31")
    assert r.status_code == 400
    assert set(err(r)["details"]) == {"evidence_urls"}


def test_not_applicable_skips_evidence(make_template, make_self, answer):
    tpl = make_template(items=DEFAULT_ITEMS)
    iid = make_self(tpl["template_id"])
    assert answer(iid, tpl["item_ids"][2], "NOT_APPLICABLE").status_code == 201


def test_item_without_requirement_needs_no_evidence(make_template, make_self, answer):
    tpl = make_template(items=DEFAULT_ITEMS)
    iid = make_self(tpl["template_id"])
    assert answer(iid, tpl["item_ids"][0], "PASS").status_code == 201


# ===== 4. Gửi phiếu =========================================================
def test_submit_success(client, full, make_template, make_self, answer_all):
    tpl = make_template()
    iid = make_self(tpl["template_id"])
    answer_all(iid, tpl)
    r = client.post(f"{API}/self-inspections/{iid}/submit", headers=full)
    assert r.status_code == 200, r.json()
    data = r.json()["data"]
    assert data["submitted_at"] is not None
    assert data["inspection"]["status"] == "SUBMITTED"


def test_submit_requires_all_items_answered(client, full, make_template, make_self, answer):
    tpl = make_template()
    iid = make_self(tpl["template_id"])
    answer(iid, tpl["item_ids"][0], "PASS")
    r = client.post(f"{API}/self-inspections/{iid}/submit", headers=full)
    assert r.status_code == 400
    assert err(r)["details"]["missing_template_item_ids"] == tpl["item_ids"][1:]
    status = client.get(f"{API}/inspections/{iid}", headers=full).json()["data"]["status"]
    assert status == "DRAFT"


def test_submit_twice_is_locked(client, full, make_template, make_self, answer_all):
    tpl = make_template()
    iid = make_self(tpl["template_id"])
    answer_all(iid, tpl)
    assert client.post(f"{API}/self-inspections/{iid}/submit", headers=full).status_code == 200
    r = client.post(f"{API}/self-inspections/{iid}/submit", headers=full)
    assert r.status_code == 409
    assert err(r)["code"] == "INSPECTION_LOCKED"


def test_submit_requires_write_permission(client, headers, make_template, make_self, answer_all):
    tpl = make_template()
    iid = make_self(tpl["template_id"])
    answer_all(iid, tpl)
    r = client.post(f"{API}/self-inspections/{iid}/submit",
                    headers=headers("self_inspection:read"))
    assert r.status_code == 403


def test_submit_unknown_inspection(client, full):
    assert client.post(f"{API}/self-inspections/9999/submit", headers=full).status_code == 404


# ===== 5. Gửi xong thì khóa, không cho sửa =================================
@pytest.fixture()
def submitted(client, full, make_template, make_self, answer_all):
    tpl = make_template()
    iid = make_self(tpl["template_id"])
    answer_all(iid, tpl)
    assert client.post(f"{API}/self-inspections/{iid}/submit", headers=full).status_code == 200
    rid = client.get(f"{API}/inspection-result-items?inspection_id={iid}",
                     headers=full).json()["data"][0]["result_item_id"]
    return {"iid": iid, "tpl": tpl, "rid": rid}


def assert_locked(resp):
    assert resp.status_code == 409, resp.json()
    assert err(resp)["code"] == "INSPECTION_LOCKED"


def test_locked_cannot_update_self_inspection(client, full, submitted):
    r = client.put(f"{API}/self-inspections/{submitted['iid']}", headers=full, json={"note": "sửa"})
    assert_locked(r)


def test_locked_cannot_delete_self_inspection(client, full, submitted):
    assert_locked(client.delete(f"{API}/self-inspections/{submitted['iid']}", headers=full))


def test_locked_cannot_update_result_item(client, full, submitted):
    r = client.put(f"{API}/inspection-result-items/{submitted['rid']}", headers=full,
                   json={"result": "NOT_APPLICABLE"})
    assert_locked(r)


def test_locked_cannot_delete_result_item(client, full, submitted):
    assert_locked(client.delete(f"{API}/inspection-result-items/{submitted['rid']}", headers=full))


def test_locked_cannot_add_result_item(answer, submitted):
    assert_locked(answer(submitted["iid"], submitted["tpl"]["item_ids"][0], "PASS"))


def test_locked_cannot_unlock_via_parent_status(client, full, submitted):
    r = client.put(f"{API}/inspections/{submitted['iid']}", headers=full, json={"status": "DRAFT"})
    assert_locked(r)


def test_locked_cannot_edit_or_delete_parent(client, full, submitted):
    iid = submitted["iid"]
    assert_locked(client.put(f"{API}/inspections/{iid}", headers=full,
                             json={"overall_result": "PASS"}))
    assert_locked(client.delete(f"{API}/inspections/{iid}", headers=full))


def test_draft_cannot_skip_to_submitted_via_parent(client, full, make_template, make_self):
    tpl = make_template()
    iid = make_self(tpl["template_id"])
    r = client.put(f"{API}/inspections/{iid}", headers=full, json={"status": "SUBMITTED"})
    assert r.status_code == 400
    assert "status" in err(r)["details"]


def test_cannot_create_self_parent_already_submitted(client, full):
    r = client.post(f"{API}/inspections", headers=full, json={
        "inspection_kind": "SELF", "facility_id": 1, "inspection_date": "2026-12-01",
        "status": "SUBMITTED"})
    assert r.status_code == 400
    assert "status" in err(r)["details"]


def test_draft_is_still_editable(client, full, make_template, make_self, answer):
    tpl = make_template(items=PLAIN_ITEMS)
    iid = make_self(tpl["template_id"])
    rid = answer(iid, tpl["item_ids"][0], "PASS").json()["data"]["result_item_id"]
    assert client.put(f"{API}/inspection-result-items/{rid}", headers=full,
                      json={"result": "NOT_APPLICABLE"}).status_code == 200
    assert client.put(f"{API}/self-inspections/{iid}", headers=full,
                      json={"note": "ok"}).status_code == 200


# ===== 6. Báo cho Manager ===================================================
def test_manager_notified_on_submit(client, full, notifier, make_template, make_self, answer_all):
    tpl = make_template()
    iid = make_self(tpl["template_id"], facility_id=5, code="TKT-NOTI")
    answer_all(iid, tpl)
    assert client.post(f"{API}/self-inspections/{iid}/submit", headers=full).status_code == 200

    assert len(notifier.calls) == 1
    call = notifier.calls[0]
    assert call["event"] == "SELF_INSPECTION_SUBMITTED"
    assert call["roles"] == ["MANAGER"]
    assert call["payload"]["self_inspection_id"] == iid
    assert call["payload"]["facility_id"] == 5
    assert call["payload"]["code"] == "TKT-NOTI"


def test_no_notification_when_submit_rejected(client, full, notifier, make_template, make_self):
    tpl = make_template()
    iid = make_self(tpl["template_id"])
    assert client.post(f"{API}/self-inspections/{iid}/submit", headers=full).status_code == 400
    assert notifier.calls == []


def test_no_second_notification_on_resubmit(client, full, notifier, make_template, make_self,
                                            answer_all):
    tpl = make_template()
    iid = make_self(tpl["template_id"])
    answer_all(iid, tpl)
    client.post(f"{API}/self-inspections/{iid}/submit", headers=full)
    client.post(f"{API}/self-inspections/{iid}/submit", headers=full)
    assert len(notifier.calls) == 1


def test_notification_failure_does_not_undo_submit(client, full, notifier, make_template,
                                                   make_self, answer_all):
    notifier.fail = True
    tpl = make_template()
    iid = make_self(tpl["template_id"])
    answer_all(iid, tpl)
    r = client.post(f"{API}/self-inspections/{iid}/submit", headers=full)
    assert r.status_code == 200
    status = client.get(f"{API}/inspections/{iid}", headers=full).json()["data"]["status"]
    assert status == "SUBMITTED"
