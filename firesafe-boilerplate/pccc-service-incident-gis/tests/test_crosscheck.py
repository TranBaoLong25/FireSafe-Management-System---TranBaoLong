"""T5-15 – Kiểm thử chéo phần vi phạm, sự cố (UC07–UC08) của trưởng nhóm. Người viết: Huỳnh Thúy Hằng.
Tập trung vào chỗ test của người viết code chưa đụng tới: phân trang, sửa sai dữ liệu, route lồng lẫn nhau, phân quyền."""
from tests.conftest import auth

ADMIN = auth()
OWNER = auth(["FACILITY_OWNER"], ["finding:read", "violation:read"])
FAC = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"
UNIT = "cccccccc-cccc-cccc-cccc-cccccccccccc"


def violation(client, code):
    body = {"code": code, "facility_id": FAC, "violation_type": "Khóa lối thoát nạn", "severity": "NGHIÊM_TRỌNG"}
    return client.post("/api/v1/violations", json=body, headers=ADMIN).json()["data"]


def test_phan_trang_vi_pham(client):
    for i in range(3):
        violation(client, f"KC-{i}")
    r = client.get("/api/v1/violations?limit=2&page=2", headers=ADMIN).json()
    assert r["meta"] == {"page": 2, "limit": 2, "total": 3} and len(r["data"]) == 1
    assert client.get("/api/v1/violations?limit=1000", headers=ADMIN).status_code == 400


def test_sua_vi_pham_sai_trang_thai_400_khong_doi_du_lieu(client):
    v = violation(client, "KC-10")
    assert client.put(f"/api/v1/violations/{v['violation_id']}", json={"status": "XONG"}, headers=ADMIN).status_code == 400
    assert client.get(f"/api/v1/violations/{v['violation_id']}", headers=ADMIN).json()["data"]["status"] == "MỚI"


def test_xu_phat_cua_vi_pham_nay_khong_lan_sang_vi_pham_khac(client):
    a, b = violation(client, "KC-20"), violation(client, "KC-21")
    client.post(f"/api/v1/violations/{a['violation_id']}/penalties", headers=ADMIN,
                json={"decision_no": "QĐ-KC-1", "decision_date": "2026-12-05", "penalty_form": "CẢNH_CÁO"})
    assert client.get(f"/api/v1/violations/{b['violation_id']}/penalties", headers=ADMIN).json()["meta"]["total"] == 0
    assert client.get(f"/api/v1/violations/{b['violation_id']}", headers=ADMIN).json()["data"]["status"] == "MỚI"


def test_ma_sai_dinh_dang_404(client):
    assert client.get("/api/v1/violations/abc", headers=ADMIN).status_code == 404
    assert client.get("/api/v1/incidents/123", headers=ADMIN).status_code == 404


def test_chu_co_so_xem_ton_tai_khong_ghi_duoc(client):
    assert client.get("/api/v1/findings", headers=OWNER).status_code == 200
    body = {"facility_id": FAC, "source_type": "SELF_INSPECTION", "description": "x", "severity": "NHẸ"}
    assert client.post("/api/v1/findings", json=body, headers=OWNER).status_code == 403
    assert client.get("/api/v1/incidents", headers=OWNER).status_code == 403


def test_loc_su_co_theo_trang_thai_va_muc_do(client):
    base = {"incident_type": "CHÁY", "occurred_at": "2026-12-05T10:00:00+07:00"}
    client.post("/api/v1/incidents", json={"code": "KC-SC1", "level": "LỚN", **base}, headers=ADMIN)
    client.post("/api/v1/incidents", json={"code": "KC-SC2", "level": "NHỎ", **base}, headers=ADMIN)
    assert client.get("/api/v1/incidents?level=LỚN", headers=ADMIN).json()["meta"]["total"] == 1
    assert client.get("/api/v1/incidents?status=TIẾP_NHẬN", headers=ADMIN).json()["meta"]["total"] == 2


def test_sua_luc_luong_qua_su_co_khac_404(client):
    base = {"incident_type": "NỔ", "occurred_at": "2026-12-05T10:00:00Z"}
    a = client.post("/api/v1/incidents", json={"code": "KC-SC3", **base}, headers=ADMIN).json()["data"]
    b = client.post("/api/v1/incidents", json={"code": "KC-SC4", **base}, headers=ADMIN).json()["data"]
    rid = client.post(f"/api/v1/incidents/{a['incident_id']}/responses", json={"unit_id": UNIT},
                      headers=ADMIN).json()["data"]["incident_response_id"]
    r = client.put(f"/api/v1/incidents/{b['incident_id']}/responses/{rid}", json={"note": "x"}, headers=ADMIN)
    assert r.status_code == 404
    assert client.delete(f"/api/v1/incidents/{b['incident_id']}/responses/{rid}", headers=ADMIN).status_code == 404
