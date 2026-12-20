"""UC06.05 – Đối chiếu kết quả kiểm tra của Công an với phiếu tự kiểm tra.
Chạy: pytest -m flow_report -v
"""
import pytest

from .conftest import API

pytestmark = pytest.mark.flow_report


def err(resp):
    return resp.json()["error"]


def compare(client, headers, iid, **params):
    return client.get(f"{API}/official-inspections/{iid}/comparison", headers=headers, params=params)


def statuses(resp):
    return [i["comparison"] for i in resp.json()["data"]["items"]]


def test_no_self_inspection_to_compare(client, full, make_completed_official):
    off = make_completed_official()
    r = compare(client, full, off["iid"])
    assert r.status_code == 200, r.json()
    data = r.json()["data"]
    assert data["self_inspection"] is None
    assert data["summary"] == {
        "total": 3, "match": 0, "self_pass_official_fail": 0,
        "self_fail_official_pass": 0, "other_difference": 0, "no_self_result": 3}
    assert set(statuses(r)) == {"NO_SELF_RESULT"}


def test_compare_matches_items_by_code(client, full, make_submitted_self, make_completed_official):
    self_id = make_submitted_self(results=("PASS", "PASS", "PASS"))
    off = make_completed_official(results=("PASS", "FAIL", "PASS"))
    r = compare(client, full, off["iid"])
    data = r.json()["data"]

    assert data["self_inspection"]["inspection_id"] == self_id
    assert data["facility_id"] == 1
    assert statuses(r) == ["MATCH", "SELF_PASS_OFFICIAL_FAIL", "MATCH"]
    assert data["summary"]["match"] == 2
    assert data["summary"]["self_pass_official_fail"] == 1

    item = data["items"][1]
    assert item["item_code"] == "C2"
    assert (item["self_result"], item["official_result"]) == ("PASS", "FAIL")
    assert item["official_finding"] == "Thiếu thiết bị"


def test_self_fail_but_official_pass(client, full, make_submitted_self, make_completed_official):
    make_submitted_self(results=("FAIL", "PASS", "PASS"))
    off = make_completed_official(results=("PASS", "PASS", "PASS"), overall="PASS")
    r = compare(client, full, off["iid"])
    assert statuses(r) == ["SELF_FAIL_OFFICIAL_PASS", "MATCH", "MATCH"]
    assert r.json()["data"]["summary"]["self_fail_official_pass"] == 1


def test_other_difference_for_not_applicable(client, full, make_submitted_self,
                                             make_completed_official):
    make_submitted_self(results=("NOT_APPLICABLE", "PASS", "PASS"))
    off = make_completed_official(results=("PASS", "PASS", "PASS"), overall="PASS")
    assert statuses(compare(client, full, off["iid"]))[0] == "OTHER_DIFFERENCE"


def test_falls_back_to_content_when_no_code(client, full, make_submitted_self,
                                            make_completed_official):
    self_items = (("Lối thoát nạn thông thoáng", False, False), ("Bình chữa cháy còn hạn", False, False))
    official_items = (("  LỐI THOÁT NẠN   thông thoáng ", False, False), ("Nội dung hoàn toàn khác", False, False))
    make_submitted_self(results=("PASS", "PASS"), items=self_items)
    off = make_completed_official(results=("FAIL", "PASS"), items=official_items)
    r = compare(client, full, off["iid"])
    assert statuses(r) == ["SELF_PASS_OFFICIAL_FAIL", "NO_SELF_RESULT"]


def test_item_code_takes_priority_over_content(client, full, make_submitted_self,
                                               make_completed_official):
    make_submitted_self(results=("PASS",), items=(("Nội dung A", False, False, "X1"),))
    off = make_completed_official(results=("PASS",), items=(("Nội dung B", False, False, "X1"),),
                                  overall="PASS")
    assert statuses(compare(client, full, off["iid"])) == ["MATCH"]


def test_official_item_without_counterpart(client, full, make_submitted_self,
                                           make_completed_official):
    make_submitted_self(results=("PASS", "PASS"), items=(("A", False, False, "C1"), ("B", False, False, "C2")))
    off = make_completed_official(results=("PASS", "PASS"),
                                  items=(("A", False, False, "C1"), ("Mục riêng", False, False, "C9")))
    assert statuses(compare(client, full, off["iid"])) == ["MATCH", "NO_SELF_RESULT"]


def test_uses_latest_submitted_self_inspection(client, full, make_submitted_self,
                                               make_completed_official):
    make_submitted_self(inspection_date="2026-11-01", results=("FAIL", "FAIL", "FAIL"))
    newer = make_submitted_self(inspection_date="2026-12-01")
    off = make_completed_official()
    assert compare(client, full, off["iid"]).json()["data"]["self_inspection"]["inspection_id"] == newer


def test_received_self_inspection_is_used(client, full, make_submitted_self, make_completed_official):
    self_id = make_submitted_self()
    assert client.post(f"{API}/self-inspections/{self_id}/receive", headers=full).status_code == 200
    off = make_completed_official()
    data = compare(client, full, off["iid"]).json()["data"]
    assert data["self_inspection"]["inspection_id"] == self_id
    assert data["self_inspection"]["status"] == "RECEIVED"


def test_ignores_draft_other_facility_and_later_forms(client, full, make_submitted_self,
                                                       make_completed_official):
    make_submitted_self(facility_id=1, submit=False)                     # chưa nộp
    make_submitted_self(facility_id=2)                                   # cơ sở khác
    make_submitted_self(facility_id=1, inspection_date="2026-12-15")     # sau ngày kiểm tra
    off = make_completed_official(facility_id=1)
    assert compare(client, full, off["iid"]).json()["data"]["self_inspection"] is None


def test_choose_self_inspection_explicitly(client, full, make_submitted_self, make_completed_official):
    older = make_submitted_self(inspection_date="2026-11-01", results=("FAIL", "FAIL", "FAIL"))
    make_submitted_self(inspection_date="2026-12-01")
    off = make_completed_official(results=("FAIL", "FAIL", "FAIL"), overall="FAIL")
    r = compare(client, full, off["iid"], self_inspection_id=older)
    assert r.json()["data"]["self_inspection"]["inspection_id"] == older
    assert statuses(r) == ["MATCH", "MATCH", "MATCH"]


def test_explicit_self_inspection_must_be_valid(client, full, make_submitted_self,
                                                make_completed_official):
    other_facility = make_submitted_self(facility_id=2)
    draft = make_submitted_self(facility_id=1, submit=False)
    off = make_completed_official(facility_id=1)
    for bad in (other_facility, draft, 99999):
        r = compare(client, full, off["iid"], self_inspection_id=bad)
        assert r.status_code == 400, bad
        assert "self_inspection_id" in err(r)["details"]


def test_comparison_permissions(client, headers, make_completed_official):
    off = make_completed_official()
    assert compare(client, headers("self_inspection:read"), off["iid"]).status_code == 403
    assert compare(client, headers("inspection:read"), off["iid"]).status_code == 200


def test_comparison_unknown_inspection(client, full):
    assert compare(client, full, 9999).status_code == 404
