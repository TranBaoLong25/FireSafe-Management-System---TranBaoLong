"""UC07 – vi phạm và quyết định xử phạt."""
from tests.conftest import auth

ADMIN = auth()
INSPECTOR = auth(["INSPECTOR"], ["violation:read", "violation:write", "penalty:read", "penalty:write"])
OWNER = auth(["FACILITY_OWNER"], ["violation:read"])
FAC = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
NO_ID = "00000000-0000-0000-0000-000000000000"


def new_violation(client, code, **kw):
    body = {"code": code, "facility_id": FAC, "violation_type": "Thiếu bình chữa cháy", "severity": "TRUNG_BÌNH", **kw}
    r = client.post("/api/v1/violations", json=body, headers=INSPECTOR)
    assert r.status_code == 201, r.text
    return r.json()["data"]


def penalty(client, url, decision_no, headers=INSPECTOR, **kw):
    body = {"decision_no": decision_no, "decision_date": "2026-12-01", "penalty_form": "CẢNH_CÁO", **kw}
    return client.post(url, json=body, headers=headers)


def test_lap_vi_pham_mac_dinh_moi_trung_ma_409(client):
    v = new_violation(client, "VP-01")
    assert v["status"] == "MỚI" and v["evidence_urls"] == []
    assert client.post("/api/v1/violations", json={"code": "VP-01", "facility_id": FAC, "violation_type": "x",
                                                   "severity": "NHẸ"}, headers=ADMIN).status_code == 409


def test_muc_do_sai_thieu_truong_400(client):
    r = client.post("/api/v1/violations", json={"code": "VP-X", "facility_id": FAC, "severity": "RẤT_NẶNG"},
                    headers=ADMIN)
    assert r.status_code == 400
    assert {d["field"] for d in r.json()["error"]["details"]} == {"violation_type", "severity"}


def test_xu_phat_doi_trang_thai_vi_pham_1_lan(client):
    v = new_violation(client, "VP-02")
    assert penalty(client, f"/api/v1/violations/{v['violation_id']}/penalties", "QĐ-01").status_code == 201
    r = penalty(client, "/api/v1/penalties", "QĐ-02", violation_id=v["violation_id"],
                penalty_form="PHẠT_TIỀN", fine_amount=2000000)
    assert r.status_code == 201 and float(r.json()["data"]["fine_amount"]) == 2000000
    assert client.get(f"/api/v1/violations/{v['violation_id']}", headers=ADMIN).json()["data"]["status"] == "ĐANG_XỬ_LÝ"
    lst = client.get(f"/api/v1/violations/{v['violation_id']}/penalties", headers=ADMIN).json()
    assert lst["meta"]["total"] == 2


def test_xu_phat_khong_keo_lui_trang_thai(client):
    v = new_violation(client, "VP-03")
    client.put(f"/api/v1/violations/{v['violation_id']}", json={"status": "ĐÃ_XỬ_LÝ"}, headers=ADMIN)
    penalty(client, f"/api/v1/violations/{v['violation_id']}/penalties", "QĐ-03")
    assert client.get(f"/api/v1/violations/{v['violation_id']}", headers=ADMIN).json()["data"]["status"] == "ĐÃ_XỬ_LÝ"


def test_xu_phat_sai(client):
    v = new_violation(client, "VP-04")
    assert penalty(client, f"/api/v1/violations/{NO_ID}/penalties", "QĐ-04").status_code == 409  # vi phạm không có
    assert penalty(client, "/api/v1/penalties", "QĐ-05", violation_id=v["violation_id"],
                   fine_amount=-1).status_code == 400
    assert penalty(client, "/api/v1/penalties", "QĐ-01", violation_id=v["violation_id"]).status_code == 409  # trùng số QĐ
    assert penalty(client, "/api/v1/penalties", "QĐ-06").status_code == 400  # thiếu violation_id


def test_loc_vi_pham_va_xoa_kem_xu_phat(client):
    v = new_violation(client, "VP-05", severity="NGHIÊM_TRỌNG")
    penalty(client, f"/api/v1/violations/{v['violation_id']}/penalties", "QĐ-07")
    assert client.get("/api/v1/violations?severity=NGHIÊM_TRỌNG", headers=ADMIN).json()["meta"]["total"] == 1
    assert client.delete(f"/api/v1/violations/{v['violation_id']}", headers=ADMIN).status_code == 204
    assert client.get(f"/api/v1/penalties?violation_id={v['violation_id']}", headers=ADMIN).json()["meta"]["total"] == 0


def test_chu_co_so_chi_xem(client):
    assert client.get("/api/v1/violations", headers=OWNER).status_code == 200
    r = client.post("/api/v1/violations", json={"code": "VP-9", "facility_id": FAC, "violation_type": "x",
                                                "severity": "NHẸ"}, headers=OWNER)
    assert r.status_code == 403
    assert client.get("/api/v1/penalties", headers=OWNER).status_code == 403
