"""Nhật ký: ghi lại đăng nhập, tạo người dùng, gán vai trò; chỉ người có audit:read được xem."""
from tests.conftest import auth, new_user

ADMIN = auth()


def test_nhat_ky_ghi_va_loc(client):
    new_user("nk1")
    client.post("/api/v1/auth/login", json={"username": "nk1", "password": "sai"})
    client.post("/api/v1/users", json={"username": "nk2", "password": "MatKhau@123", "full_name": "x"}, headers=ADMIN)
    r = client.get("/api/v1/audit-logs?action=LOGIN_FAILED", headers=ADMIN).json()
    assert r["meta"]["total"] == 1
    assert client.get("/api/v1/audit-logs?action=USER_CREATE", headers=ADMIN).json()["meta"]["total"] == 1
    assert client.get("/api/v1/audit-logs", headers=auth(["INSPECTOR"], ["user:read"])).status_code == 403
