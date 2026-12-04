"""UC08 – sự cố cháy, nổ, CNCH; lực lượng điều đến; điều tra; tài liệu."""
from tests.conftest import auth

ADMIN = auth()
INSPECTOR = auth(["INSPECTOR"], ["incident:read", "incident:write"])
VIEWER = auth(["VIEWER"], ["incident:read"])
UNIT = "cccccccc-cccc-cccc-cccc-cccccccccccc"
NO_ID = "00000000-0000-0000-0000-000000000000"


def new_incident(client, code, **kw):
    body = {"code": code, "incident_type": "CHÁY", "occurred_at": "2026-12-01T08:00:00+07:00", **kw}
    r = client.post("/api/v1/incidents", json=body, headers=INSPECTOR)
    assert r.status_code == 201, r.text
    return r.json()["data"]


def test_tiep_nhan_su_co(client):
    i = new_incident(client, "SC-01", latitude=10.77, longitude=106.70, address="Q1, TP.HCM")
    assert i["status"] == "TIẾP_NHẬN" and i["death_count"] == 0 and i["latitude"] == 10.77


def test_du_lieu_su_co_sai_400(client):
    base = {"incident_type": "CHÁY", "occurred_at": "2026-12-01T08:00:00Z"}
    for bad in [{"incident_type": "LŨ"}, {"latitude": 95}, {"longitude": -200}, {"death_count": -1},
                {"level": "KHỦNG"}, {"occurred_at": "hôm qua"}]:
        r = client.post("/api/v1/incidents", json={"code": "SC-X", **base, **bad}, headers=ADMIN)
        assert r.status_code == 400, bad


def test_dieu_luc_luong_doi_trang_thai_1_lan(client):
    i = new_incident(client, "SC-02")
    url = f"/api/v1/incidents/{i['incident_id']}/responses"
    r = client.post(url, json={"unit_id": UNIT, "vehicle_count": 2, "personnel_count": 10}, headers=INSPECTOR)
    assert r.status_code == 201 and r.json()["data"]["incident_id"] == i["incident_id"]
    assert client.get(f"/api/v1/incidents/{i['incident_id']}", headers=ADMIN).json()["data"]["status"] == "ĐANG_XỬ_LÝ"
    client.put(f"/api/v1/incidents/{i['incident_id']}", json={"status": "ĐÃ_DẬP_TẮT"}, headers=ADMIN)
    client.post(url, json={"unit_id": UNIT, "vehicle_count": 1}, headers=INSPECTOR)
    assert client.get(f"/api/v1/incidents/{i['incident_id']}", headers=ADMIN).json()["data"]["status"] == "ĐÃ_DẬP_TẮT"
    assert client.get(url, headers=ADMIN).json()["meta"]["total"] == 2


def test_luc_luong_sai(client):
    i = new_incident(client, "SC-03")
    assert client.post(f"/api/v1/incidents/{NO_ID}/responses", json={"unit_id": UNIT}, headers=ADMIN).status_code == 409
    assert client.post(f"/api/v1/incidents/{i['incident_id']}/responses", json={"unit_id": UNIT, "vehicle_count": -2},
                       headers=ADMIN).status_code == 400


def test_sua_xoa_luc_luong_theo_dung_su_co(client):
    a, b = new_incident(client, "SC-04"), new_incident(client, "SC-05")
    resp = client.post(f"/api/v1/incidents/{a['incident_id']}/responses", json={"unit_id": UNIT}, headers=ADMIN).json()["data"]
    rid = resp["incident_response_id"]
    assert client.get(f"/api/v1/incidents/{b['incident_id']}/responses/{rid}", headers=ADMIN).status_code == 404
    r = client.put(f"/api/v1/incidents/{a['incident_id']}/responses/{rid}", json={"note": "Đến sau 7 phút"}, headers=ADMIN)
    assert r.json()["data"]["note"] == "Đến sau 7 phút"
    assert client.delete(f"/api/v1/incidents/{a['incident_id']}/responses/{rid}", headers=ADMIN).status_code == 204


def test_dieu_tra_tai_lieu_va_loc(client):
    i = new_incident(client, "SC-06", incident_type="NỔ")
    inv = client.post(f"/api/v1/incidents/{i['incident_id']}/investigations",
                      json={"investigator_id": UNIT, "conclusion": "Rò rỉ khí gas"}, headers=ADMIN)
    assert inv.status_code == 201
    att = client.post(f"/api/v1/incidents/{i['incident_id']}/attachments",
                      json={"file_url": "anh1.jpg", "file_type": "IMAGE"}, headers=ADMIN)
    assert att.status_code == 201
    assert client.get("/api/v1/incidents?incident_type=NỔ", headers=ADMIN).json()["meta"]["total"] == 1
    assert client.delete(f"/api/v1/incidents/{i['incident_id']}", headers=ADMIN).status_code == 204
    assert client.get(f"/api/v1/incidents/{i['incident_id']}/attachments", headers=ADMIN).json()["meta"]["total"] == 0


def test_phan_quyen(client):
    assert client.get("/api/v1/incidents", headers=VIEWER).status_code == 200
    r = client.post("/api/v1/incidents", json={"code": "SC-9", "incident_type": "CHÁY",
                                               "occurred_at": "2026-12-01T08:00:00Z"}, headers=VIEWER)
    assert r.status_code == 403
    assert client.get("/api/v1/incidents").status_code == 401
