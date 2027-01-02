"""T5-03 – quản lý người dùng và gán vai trò."""
from tests.conftest import auth

ADMIN = auth()
VIEWER = auth(["VIEWER"], ["user:read"])
OWNER = auth(["FACILITY_OWNER"], ["facility:read"])
NO_ID = "00000000-0000-0000-0000-000000000000"


def new(client, username, **kw):
    body = {"username": username, "password": "MatKhau@123", "full_name": f"Cán bộ {username}", **kw}
    return client.post("/api/v1/users", json=body, headers=ADMIN)


def test_them_nguoi_dung_khong_tra_mat_khau(client):
    r = new(client, "nv01", email="nv01@pccc.vn")
    assert r.status_code == 201
    u = r.json()["data"]
    assert u["status"] == "ACTIVE" and "password_hash" not in u and "password" not in u
    assert "password_hash" not in client.get(f"/api/v1/users/{u['user_id']}", headers=ADMIN).json()["data"]
    assert all("password_hash" not in x for x in client.get("/api/v1/users", headers=ADMIN).json()["data"])


def test_trung_ten_409_du_lieu_sai_400(client):
    new(client, "nv02")
    assert new(client, "nv02").status_code == 409
    assert new(client, "nv03", password="ngan").status_code == 400          # mật khẩu dưới 8 ký tự
    assert new(client, "a b", ).status_code == 400                          # tên đăng nhập có dấu cách
    assert new(client, "nv04", email="khong-phai-email").status_code == 400
    assert new(client, "nv05", status="XOA").status_code == 400


def test_sua_va_loc_nguoi_dung(client):
    u = new(client, "nv06").json()["data"]
    r = client.put(f"/api/v1/users/{u['user_id']}", json={"full_name": "Nguyễn Văn A", "status": "INACTIVE"}, headers=ADMIN)
    assert r.json()["data"]["full_name"] == "Nguyễn Văn A" and "password_hash" not in r.json()["data"]
    assert client.get("/api/v1/users?status=INACTIVE", headers=ADMIN).json()["meta"]["total"] >= 1


def test_gan_va_bo_vai_tro(client):
    u = new(client, "nv07").json()["data"]
    url = f"/api/v1/users/{u['user_id']}/roles"
    r = client.post(url, json={"role_code": "INSPECTOR"}, headers=ADMIN)
    assert r.status_code == 201 and [x["code"] for x in r.json()["data"]] == ["INSPECTOR"]
    assert client.post(url, json={"role_code": "INSPECTOR"}, headers=ADMIN).status_code == 409  # gán trùng
    assert client.post(url, json={"role_code": "KHONG_CO"}, headers=ADMIN).status_code == 400
    assert client.post(url, json={"role_code": "VIEWER", "scope_type": "FACILITY"}, headers=ADMIN).status_code == 400
    ur = client.get(url, headers=ADMIN).json()["data"][0]["user_role_id"]
    assert client.delete(f"{url}/{ur}", headers=ADMIN).status_code == 204
    assert client.get(url, headers=ADMIN).json()["data"] == []
    assert client.post(f"/api/v1/users/{NO_ID}/roles", json={"role_code": "VIEWER"}, headers=ADMIN).status_code == 404


def test_gan_vai_tro_chu_co_so_theo_co_so(client):
    u = new(client, "chucoso1").json()["data"]
    r = client.post(f"/api/v1/users/{u['user_id']}/roles", headers=ADMIN, json={
        "role_code": "FACILITY_OWNER", "scope_type": "FACILITY", "scope_id": "12"})
    assert r.status_code == 201
    role = r.json()["data"][0]
    assert (role["scope_type"], role["scope_id"]) == ("FACILITY", "12")


def test_pham_vi_vai_tro_phai_hop_le(client):
    u = new(client, "phamvi1").json()["data"]
    unit = client.post("/api/v1/units", json={"code": "DV-PV", "name": "Đội 1"}, headers=ADMIN).json()["data"]
    url = f"/api/v1/users/{u['user_id']}/roles"

    def assign(role, kind=None, sid=None):
        return client.post(url, headers=ADMIN, json={"role_code": role, "scope_type": kind, "scope_id": sid}).status_code
    assert assign("FACILITY_OWNER") == 400                          # chủ cơ sở phải có cơ sở
    assert assign("FACILITY_OWNER", "UNIT", unit["unit_id"]) == 400
    assert assign("FACILITY_OWNER", "FACILITY", "abc") == 400
    assert assign("INSPECTOR", "UNIT", NO_ID) == 400                # đơn vị không tồn tại
    assert assign("INSPECTOR", "UNIT", unit["unit_id"]) == 201
    assert assign("FACILITY_OWNER", "FACILITY", "1") == 201
    assert assign("FACILITY_OWNER", "FACILITY", "2") == 201         # một người có thể có nhiều cơ sở
    assert assign("FACILITY_OWNER", "FACILITY", "2") == 409


def test_mo_khoa_tai_khoan(client):
    u = new(client, "nv08", status="LOCKED").json()["data"]
    r = client.post(f"/api/v1/users/{u['user_id']}/unlock", headers=ADMIN)
    assert r.json()["data"]["status"] == "ACTIVE" and r.json()["data"]["failed_login_count"] == 0


def test_phan_quyen_nguoi_dung(client):
    assert client.get("/api/v1/users", headers=VIEWER).status_code == 200
    assert client.post("/api/v1/users", json={"username": "x1", "password": "MatKhau@123", "full_name": "x"},
                       headers=VIEWER).status_code == 403
    assert client.get("/api/v1/users", headers=OWNER).status_code == 403
    assert client.get("/api/v1/users").status_code == 401
