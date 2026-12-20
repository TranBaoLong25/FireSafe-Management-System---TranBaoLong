"""UC06.06 – Hệ thống tự tạo dự thảo biên bản từ kết quả kiểm tra.
Chạy: pytest -m flow_report -v
"""
import pytest

from .conftest import API

pytestmark = pytest.mark.flow_report


def err(resp):
    return resp.json()["error"]


def generate(client, headers, iid):
    return client.post(f"{API}/official-inspections/{iid}/generate-report", headers=headers)


def test_generate_draft_report(client, full, make_completed_official):
    off = make_completed_official(results=("PASS", "FAIL", "PASS"))
    r = generate(client, full, off["iid"])
    assert r.status_code == 200, r.json()
    data = r.json()["data"]

    assert data["status"] == "DRAFT"
    assert data["report_no"] == f"BB-KT-{off['iid']}"
    assert data["generated_at"] is not None
    assert data["signatures"] == []
    assert "Tổng số mục: 3 - Đạt: 2 - Không đạt: 1" in data["content"]
    assert "Bình chữa cháy còn hạn kiểm định" in data["content"]
    assert "Phát hiện: Thiếu thiết bị" in data["content"]
    assert "Kiến nghị: Bổ sung ngay" in data["content"]
    assert "Kết luận chung: Không đạt" in data["conclusion"]
    assert "1 mục không đạt" in data["conclusion"]


def test_draft_lists_inspection_team(client, full, make_completed_official):
    content = generate(client, full, make_completed_official()["iid"]).json()["data"]["content"]
    assert "Trưởng đoàn: người dùng số 5" in content
    assert "Thành viên: người dùng số 6" in content


def test_draft_without_self_inspection(client, full, make_completed_official):
    content = generate(client, full, make_completed_official()["iid"]).json()["data"]["content"]
    assert "chưa có phiếu tự kiểm tra đã nộp" in content


def test_draft_includes_comparison_with_self_inspection(client, full, make_submitted_self,
                                                        make_completed_official):
    make_submitted_self(results=("PASS", "PASS", "PASS"))
    off = make_completed_official(results=("PASS", "FAIL", "PASS"))
    data = generate(client, full, off["iid"]).json()["data"]
    assert "khớp 2/3 mục" in data["content"]
    assert "Mục cơ sở tự đánh giá Đạt nhưng kiểm tra Không đạt:" in data["content"]
    assert "  - Bình chữa cháy còn hạn kiểm định" in data["content"]
    assert "1 mục cơ sở tự đánh giá chưa đúng thực tế" in data["conclusion"]


def test_draft_when_everything_passes(client, full, make_completed_official):
    off = make_completed_official(results=("PASS", "PASS", "PASS"), overall="PASS")
    data = generate(client, full, off["iid"]).json()["data"]
    assert "Không có mục không đạt." in data["content"]
    assert "Kết luận chung: Đạt." in data["conclusion"]


def test_generate_again_refreshes_the_draft(client, full, make_completed_official):
    iid = make_completed_official()["iid"]
    first = generate(client, full, iid).json()["data"]
    rid = first["inspection_report_id"]
    client.put(f"{API}/inspection-reports/{rid}", headers=full, json={"content": "sửa tay"})

    again = generate(client, full, iid)
    assert again.status_code == 200
    assert again.json()["data"]["inspection_report_id"] == rid
    assert again.json()["data"]["content"] == first["content"]
    listing = client.get(f"{API}/inspection-reports?official_inspection_id={iid}", headers=full)
    assert listing.json()["meta"]["total"] == 1


def test_generate_reuses_a_manual_draft(client, full, make_completed_official):
    iid = make_completed_official()["iid"]
    r = client.post(f"{API}/inspection-reports", headers=full, json={
        "official_inspection_id": iid, "report_no": "BB-TAY", "report_date": "2026-12-20"})
    assert r.status_code == 201
    data = generate(client, full, iid).json()["data"]
    assert data["report_no"] == "BB-TAY"
    assert "BIÊN BẢN KIỂM TRA" in data["content"]


def test_cannot_generate_before_inspection_is_completed(client, full, make_official):
    r = generate(client, full, make_official())  # mới PLANNED
    assert r.status_code == 409 and err(r)["code"] == "INVALID_TRANSITION"


def test_cannot_regenerate_after_signing(client, full, make_completed_official):
    iid = make_completed_official()["iid"]
    rid = generate(client, full, iid).json()["data"]["inspection_report_id"]
    assert client.post(f"{API}/inspection-reports/{rid}/sign-officer", headers=full).status_code == 200
    r = generate(client, full, iid)
    assert r.status_code == 409 and err(r)["code"] == "INVALID_TRANSITION"


def test_generate_needs_write_permission(client, headers, make_completed_official):
    r = generate(client, headers("inspection:read"), make_completed_official()["iid"])
    assert r.status_code == 403


def test_generate_unknown_inspection(client, full):
    assert generate(client, full, 9999).status_code == 404


def test_generated_report_is_visible_from_the_inspection(client, full, make_completed_official):
    iid = make_completed_official()["iid"]
    generate(client, full, iid)
    data = client.get(f"{API}/official-inspections/{iid}", headers=full).json()["data"]
    assert data["report"]["status"] == "DRAFT"
    assert data["report"]["generated_at"] is not None
