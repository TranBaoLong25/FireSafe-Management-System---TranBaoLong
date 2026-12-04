"""UC07.01–07.03 – kiến nghị khắc phục: thời hạn, 6 trạng thái, gia hạn có lịch sử."""
from datetime import date, timedelta

import pytest
from sqlalchemy import text

from app.core.database import db
from app.services.findings import today
from tests.conftest import auth

ADMIN = auth()
INSPECTOR = auth(["INSPECTOR"], ["finding:read", "finding:write"])
OWNER = auth(["FACILITY_OWNER"], ["finding:read", "remediation:write"])
FAC = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
NO_ID = "00000000-0000-0000-0000-000000000000"


def d(days: int) -> str:
    return (today() + timedelta(days=days)).isoformat()


@pytest.fixture()
def finding(client):
    r = client.post("/api/v1/findings", json={"facility_id": FAC, "source_type": "OFFICIAL_INSPECTION",
                                              "description": "Lối thoát nạn bị chắn", "severity": "NGHIÊM_TRỌNG"},
                    headers=ADMIN)
    return r.json()["data"]["finding_id"]


def new_rec(client, finding, deadline=7, send=True):
    r = client.post(f"/api/v1/findings/{finding}/recommendations",
                    json={"content": "Dọn lối thoát nạn", "deadline": d(deadline)}, headers=INSPECTOR)
    assert r.status_code == 201, r.text
    rec = r.json()["data"]
    if send:
        rec = client.post(f"/api/v1/recommendations/{rec['recommendation_id']}/send", headers=INSPECTOR).json()["data"]
    return rec


def act(client, rec, action, body=None, headers=INSPECTOR):
    return client.post(f"/api/v1/recommendations/{rec['recommendation_id']}/{action}", json=body, headers=headers)


def test_lap_kien_nghi_thoi_han_khong_truoc_hom_nay(client, finding):
    rec = new_rec(client, finding, deadline=0, send=False)
    assert rec["status"] == "MỚI_GHI_NHẬN" and rec["deadline"] == d(0)
    r = client.post(f"/api/v1/findings/{finding}/recommendations",
                    json={"content": "x", "deadline": d(-1)}, headers=INSPECTOR)
    assert r.status_code == 400 and r.json()["error"]["details"][0]["field"] == "deadline"
    r = client.post(f"/api/v1/findings/{NO_ID}/recommendations", json={"content": "x", "deadline": d(1)}, headers=ADMIN)
    assert r.status_code == 404
    assert client.get(f"/api/v1/findings/{finding}/recommendations", headers=ADMIN).json()["meta"]["total"] == 1


def test_luong_day_du_den_da_khac_phuc(client, finding):
    rec = new_rec(client, finding)
    assert rec["status"] == "CHỜ_KHẮC_PHỤC"
    r = act(client, rec, "report-done", {"result_note": "Đã dọn", "evidence_urls": ["anh1.jpg"]}, headers=OWNER)
    assert r.status_code == 200 and r.json()["data"]["status"] == "CHỜ_XÁC_MINH"
    assert r.json()["data"]["evidence_urls"] == ["anh1.jpg"]
    r = act(client, rec, "verify", {"passed": True})
    assert r.json()["data"]["status"] == "ĐÃ_KHẮC_PHỤC" and r.json()["data"]["verified_at"]


def test_xac_minh_chua_dat_quay_lai_cho_khac_phuc(client, finding):
    rec = new_rec(client, finding)
    act(client, rec, "report-done", {"result_note": "Đã dọn"}, headers=OWNER)
    assert act(client, rec, "verify", {"passed": False}).json()["data"]["status"] == "CHỜ_KHẮC_PHỤC"


def test_sai_trang_thai_409(client, finding):
    rec = new_rec(client, finding, send=False)
    r = act(client, rec, "report-done", {"result_note": "x"}, headers=OWNER)
    assert r.status_code == 409 and r.json()["error"]["code"] == "INVALID_STATUS"
    assert act(client, rec, "verify", {"passed": True}).status_code == 409
    act(client, rec, "send")
    assert act(client, rec, "send").status_code == 409


def test_qua_han_tu_chuyen_trang_thai(client, finding):
    rec = new_rec(client, finding)
    with db.engine.begin() as c:
        c.execute(text("UPDATE recommendations SET deadline = :d WHERE recommendation_id = :id"),
                  {"d": date.fromisoformat(d(-2)), "id": rec["recommendation_id"]})
    r = client.get(f"/api/v1/recommendations/{rec['recommendation_id']}", headers=ADMIN)
    assert r.json()["data"]["status"] == "QUÁ_HẠN"
    assert client.get("/api/v1/recommendations?status=QUÁ_HẠN", headers=ADMIN).json()["meta"]["total"] >= 1
    # quá hạn vẫn được báo đã khắc phục
    assert act(client, rec, "report-done", {"result_note": "Làm trễ"}, headers=OWNER).json()["data"]["status"] == "CHỜ_XÁC_MINH"


def test_gia_han_luu_lich_su_va_ly_do(client, finding):
    rec = new_rec(client, finding, deadline=3)
    r = act(client, rec, "extend", {"new_deadline": d(10), "reason": "Chờ nhà thầu thi công"})
    assert r.status_code == 200 and r.json()["data"]["deadline"] == d(10)
    act(client, rec, "extend", {"new_deadline": d(20), "reason": "Thiếu vật tư"})
    hist = client.get(f"/api/v1/recommendations/{rec['recommendation_id']}/extensions", headers=ADMIN).json()["data"]
    assert [(h["old_deadline"], h["new_deadline"], h["reason"]) for h in hist] == [
        (d(3), d(10), "Chờ nhà thầu thi công"), (d(10), d(20), "Thiếu vật tư")]


def test_gia_han_sai(client, finding):
    rec = new_rec(client, finding, deadline=5)
    assert act(client, rec, "extend", {"new_deadline": d(5), "reason": "x"}).status_code == 400  # không sau hạn cũ
    assert act(client, rec, "extend", {"new_deadline": d(9), "reason": ""}).status_code == 400   # thiếu lý do
    assert act(client, rec, "extend", {"new_deadline": d(9)}).status_code == 400


def test_gia_han_khi_qua_han_thi_ve_cho_khac_phuc(client, finding):
    rec = new_rec(client, finding)
    with db.engine.begin() as c:
        c.execute(text("UPDATE recommendations SET deadline = :d WHERE recommendation_id = :id"),
                  {"d": date.fromisoformat(d(-1)), "id": rec["recommendation_id"]})
    assert act(client, rec, "extend", {"new_deadline": d(0), "reason": "Ốm"}).json()["data"]["status"] == "CHỜ_KHẮC_PHỤC"


def test_chuyen_xu_ly_vi_pham_tao_vi_pham(client, finding):
    rec = new_rec(client, finding)
    r = act(client, rec, "escalate", {"violation_code": "VP-KN-01", "violation_type": "Không khắc phục kiến nghị"})
    data = r.json()["data"]
    assert r.status_code == 200 and data["status"] == "CHUYỂN_XỬ_LÝ_VI_PHẠM"
    v = client.get(f"/api/v1/violations/{data['violation_id']}", headers=ADMIN).json()["data"]
    assert v["finding_id"] == finding and v["facility_id"] == FAC and v["severity"] == "NGHIÊM_TRỌNG"


def test_phan_quyen(client, finding):
    rec = new_rec(client, finding)
    assert act(client, rec, "verify", {"passed": True}, headers=OWNER).status_code == 403   # chủ cơ sở không tự xác minh
    assert act(client, rec, "extend", {"new_deadline": d(30), "reason": "x"}, headers=OWNER).status_code == 403
    r = client.post(f"/api/v1/findings/{finding}/recommendations", json={"content": "x", "deadline": d(1)}, headers=OWNER)
    assert r.status_code == 403
