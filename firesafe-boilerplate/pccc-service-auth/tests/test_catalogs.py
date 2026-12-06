"""T5-16 – UC01.06 danh mục dùng chung: chỉ Admin sửa, không xóa mà chỉ ngừng sử dụng."""
from tests.conftest import auth

ADMIN = auth()
VIEWER = auth(["VIEWER"], ["catalog:read"])


def test_danh_muc_co_san_dung_thu_tu(client):
    r = client.get("/api/v1/catalogs?catalog_type=LOAI_SU_CO", headers=VIEWER)
    assert [c["code"] for c in r.json()["data"]] == ["CHÁY", "NỔ", "CNCH", "SỰ_CỐ_KHÁC"]
    r = client.get("/api/v1/catalogs?catalog_type=MUC_DO_SU_CO", headers=VIEWER)
    assert [c["code"] for c in r.json()["data"]] == ["NHỎ", "TRUNG_BÌNH", "LỚN", "RẤT_LỚN"]


def test_them_dia_ban_cha_con_trung_ma(client):
    tinh = client.post("/api/v1/catalogs", json={"catalog_type": "DIA_BAN", "code": "HCM", "name": "TP. Hồ Chí Minh"},
                       headers=ADMIN).json()["data"]
    r = client.post("/api/v1/catalogs", headers=ADMIN, json={"catalog_type": "DIA_BAN", "code": "BEN_THANH",
                                                             "name": "Phường Bến Thành", "parent_id": tinh["catalog_id"]})
    assert r.status_code == 201
    assert client.get(f"/api/v1/catalogs?parent_id={tinh['catalog_id']}", headers=ADMIN).json()["meta"]["total"] == 1
    dup = {"catalog_type": "DIA_BAN", "code": "HCM", "name": "Trùng"}
    assert client.post("/api/v1/catalogs", json=dup, headers=ADMIN).status_code == 409
    same_code_other_type = {"catalog_type": "LOAI_CO_SO", "code": "HCM", "name": "Khác loại thì được"}
    assert client.post("/api/v1/catalogs", json=same_code_other_type, headers=ADMIN).status_code == 201
    assert client.post("/api/v1/catalogs", json={"catalog_type": "KHAC", "code": "X", "name": "x"},
                       headers=ADMIN).status_code == 400


def test_chi_admin_sua(client):
    cid = client.get("/api/v1/catalogs?catalog_type=LOAI_SU_CO&code=CNCH", headers=ADMIN).json()["data"][0]["catalog_id"]
    r = client.put(f"/api/v1/catalogs/{cid}", json={"name": "Cứu nạn cứu hộ"}, headers=ADMIN)
    assert r.json()["data"]["name"] == "Cứu nạn cứu hộ"
    assert client.put(f"/api/v1/catalogs/{cid}", json={"name": "x"}, headers=VIEWER).status_code == 403
    assert client.post(f"/api/v1/catalogs/{cid}/deactivate", headers=VIEWER).status_code == 403
    assert client.post("/api/v1/catalogs", json={"catalog_type": "DIA_BAN", "code": "Q1", "name": "Quận 1"},
                       headers=VIEWER).status_code == 403


def test_khong_xoa_chi_ngung_su_dung(client):
    cid = client.get("/api/v1/catalogs?code=SỰ_CỐ_KHÁC", headers=ADMIN).json()["data"][0]["catalog_id"]
    assert client.delete(f"/api/v1/catalogs/{cid}", headers=ADMIN).status_code == 405  # không có API xóa
    assert client.post(f"/api/v1/catalogs/{cid}/deactivate", headers=ADMIN).json()["data"]["is_active"] is False
    active = client.get("/api/v1/catalogs?catalog_type=LOAI_SU_CO&is_active=true", headers=ADMIN).json()["data"]
    assert "SỰ_CỐ_KHÁC" not in [c["code"] for c in active]
    assert client.post(f"/api/v1/catalogs/{cid}/activate", headers=ADMIN).json()["data"]["is_active"] is True
    assert client.post("/api/v1/catalogs/00000000-0000-0000-0000-000000000000/activate",
                       headers=ADMIN).status_code == 404
