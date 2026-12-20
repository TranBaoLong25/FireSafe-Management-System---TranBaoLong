"""T5-01 – đăng nhập, token, đăng xuất, khóa tài khoản khi sai nhiều lần."""
import jwt
from sqlalchemy import text

from app.core.database import db
from tests.conftest import SECRET, new_user

PASS = "CanBo@2026"


def login(client, username, password=PASS):
    return client.post("/api/v1/auth/login", json={"username": username, "password": password})


def test_dang_nhap_dung_tra_token_va_quyen(client):
    uid = new_user("canbo1")
    r = login(client, "canbo1")
    assert r.status_code == 200
    d = r.json()["data"]
    assert d["roles"] == ["INSPECTOR"] and "violation:write" in d["permissions"] and d["token_type"] == "bearer"
    p = jwt.decode(d["access_token"], SECRET, algorithms=["HS256"])
    assert p["sub"] == uid and p["username"] == "canbo1" and "violation:write" in p["permissions"]
    with db.engine.begin() as c:
        row = c.execute(text("SELECT password_hash, last_login_at FROM users WHERE user_id = :u"), {"u": uid}).one()
    assert row.password_hash.startswith("$2") and row.last_login_at is not None  # mật khẩu mã hóa bcrypt


def test_me_va_khong_token(client):
    new_user("canbo2")
    tok = login(client, "canbo2").json()["data"]["access_token"]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tok}"}).json()["data"]
    assert me["username"] == "canbo2" and me["roles"] == ["INSPECTOR"] and "password_hash" not in me
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/auth/me", headers={"Authorization": "Bearer abc"}).status_code == 401


def test_sai_mat_khau_hoac_khong_co_tai_khoan_401_cung_thong_bao(client):
    new_user("canbo3")
    a, b = login(client, "canbo3", "sai"), login(client, "khongco", "sai")
    assert a.status_code == b.status_code == 401
    assert a.json()["error"]["message"] == b.json()["error"]["message"]
    assert client.post("/api/v1/auth/login", json={"username": "canbo3"}).status_code == 400


def test_sai_5_lan_khoa_15_phut(client):
    uid = new_user("khoa1")
    for _ in range(5):
        assert login(client, "khoa1", "sai").status_code == 401
    with db.engine.begin() as c:
        row = c.execute(text("SELECT failed_login_count, locked_until > now() + interval '14 minutes' AS locked "
                             "FROM users WHERE user_id = :u"), {"u": uid}).one()
    assert row.failed_login_count == 5 and row.locked
    r = login(client, "khoa1")  # đúng mật khẩu vẫn bị chặn
    assert r.status_code == 423 and r.json()["error"]["code"] == "LOCKED"


def test_het_han_khoa_dang_nhap_lai_duoc_va_dem_lai_tu_dau(client):
    uid = new_user("khoa2")
    with db.engine.begin() as c:
        c.execute(text("UPDATE users SET failed_login_count = 5, locked_until = now() - interval '1 minute' "
                       "WHERE user_id = :u"), {"u": uid})
    assert login(client, "khoa2", "sai").status_code == 401
    with db.engine.begin() as c:
        row = c.execute(text("SELECT failed_login_count, locked_until FROM users WHERE user_id = :u"), {"u": uid}).one()
    assert row.failed_login_count == 1 and row.locked_until is None
    assert login(client, "khoa2").status_code == 200


def test_dang_nhap_dung_thi_dem_sai_ve_0(client):
    uid = new_user("canbo4")
    login(client, "canbo4", "sai")
    login(client, "canbo4")
    with db.engine.begin() as c:
        assert c.execute(text("SELECT failed_login_count FROM users WHERE user_id = :u"), {"u": uid}).scalar() == 0


def test_tai_khoan_ngung_hoat_dong_423(client):
    new_user("ngung1", status="INACTIVE")
    assert login(client, "ngung1").status_code == 423


def test_refresh_xoay_vong(client):
    new_user("rf1")
    rt = login(client, "rf1").json()["data"]["refresh_token"]
    r = client.post("/api/v1/auth/refresh", json={"refresh_token": rt})
    assert r.status_code == 200 and r.json()["data"]["refresh_token"] != rt
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": rt}).status_code == 401  # token cũ đã thu hồi
    assert client.post("/api/v1/auth/refresh", json={}).status_code == 400


def test_dang_xuat_thu_hoi_refresh_token(client):
    new_user("lo1")
    d = login(client, "lo1").json()["data"]
    h = {"Authorization": f"Bearer {d['access_token']}"}
    assert client.post("/api/v1/auth/logout", json={"refresh_token": d["refresh_token"]}, headers=h).status_code == 204
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": d["refresh_token"]}).status_code == 401
    assert client.post("/api/v1/auth/logout", json={}).status_code == 401  # phải đăng nhập mới đăng xuất


def test_nhat_ky_dang_nhap(client):
    with db.engine.begin() as c:
        actions = set(c.execute(text("SELECT action FROM audit_logs")).scalars())
    assert {"LOGIN_SUCCESS", "LOGIN_FAILED", "LOGOUT"} <= actions


def test_doi_mat_khau(client):
    new_user("doimk1")
    d = login(client, "doimk1").json()["data"]
    h = {"Authorization": f"Bearer {d['access_token']}"}
    url = "/api/v1/auth/change-password"
    assert client.post(url, json={"old_password": "sai", "new_password": "MoiMoi@2026"}, headers=h).status_code == 400
    assert client.post(url, json={"old_password": PASS, "new_password": "ngan"}, headers=h).status_code == 400
    assert client.post(url, json={"old_password": PASS, "new_password": PASS}, headers=h).status_code == 400
    assert client.post(url, json={"old_password": PASS, "new_password": "MoiMoi@2026"}).status_code == 401
    assert client.post(url, json={"old_password": PASS, "new_password": "MoiMoi@2026"}, headers=h).status_code == 204
    assert login(client, "doimk1").status_code == 401
    assert login(client, "doimk1", "MoiMoi@2026").status_code == 200
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": d["refresh_token"]}).status_code == 401
