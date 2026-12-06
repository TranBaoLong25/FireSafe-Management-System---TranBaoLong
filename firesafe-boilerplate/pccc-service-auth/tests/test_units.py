"""T5-03 – đơn vị (cây đơn vị cha – con)."""
from tests.conftest import auth

ADMIN = auth()


def test_don_vi_cha_con_va_loc(client):
    cha = client.post("/api/v1/units", json={"code": "PC07", "name": "Phòng Cảnh sát PCCC và CNCH",
                                             "level": "TINH"}, headers=ADMIN).json()["data"]
    r = client.post("/api/v1/units", json={"code": "DOI1", "name": "Đội 1", "parent_id": cha["unit_id"],
                                           "level": "DOI"}, headers=ADMIN)
    assert r.status_code == 201
    assert client.get(f"/api/v1/units?parent_id={cha['unit_id']}", headers=ADMIN).json()["meta"]["total"] == 1
    assert client.post("/api/v1/units", json={"code": "PC07", "name": "Trùng"}, headers=ADMIN).status_code == 409
    no_parent = {"code": "DOI9", "name": "x", "parent_id": "00000000-0000-0000-0000-000000000000"}
    assert client.post("/api/v1/units", json=no_parent, headers=ADMIN).status_code == 409


def test_khong_tu_lam_cha_cua_minh(client):
    u = client.post("/api/v1/units", json={"code": "DOI2", "name": "Đội 2"}, headers=ADMIN).json()["data"]
    r = client.put(f"/api/v1/units/{u['unit_id']}", json={"parent_id": u["unit_id"]}, headers=ADMIN)
    assert r.status_code == 400
