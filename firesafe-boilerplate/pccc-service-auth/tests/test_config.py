"""T9-06 – cấu hình hệ thống: có hiệu lực ngay, ghi nhật ký, chỉ Admin sửa."""
from tests.conftest import auth, new_user

ADMIN = auth()
URL = "/api/v1/system-config"
DEFAULT = {"max_failed_logins": 5, "lock_minutes": 15, "idle_minutes": 30}


def login(client, username, password="CanBo@2026"):
    return client.post("/api/v1/auth/login", json={"username": username, "password": password}).status_code


def test_ai_dang_nhap_cung_doc_duoc_chi_admin_sua(client):
    assert client.get(URL).status_code == 401
    manager = auth(["MANAGER"], ["report:write"])
    assert client.get(URL, headers=manager).json()["data"] == DEFAULT
    assert client.put(URL, json=DEFAULT, headers=manager).status_code == 403


def test_gia_tri_ngoai_gioi_han_400(client):
    for bad in ({"max_failed_logins": 2}, {"max_failed_logins": 21}, {"lock_minutes": 0}, {"idle_minutes": 481}, {"idle_minutes": "x"}):
        assert client.put(URL, json={**DEFAULT, **bad}, headers=ADMIN).status_code == 400
    assert client.get(URL, headers=ADMIN).json()["data"] == DEFAULT


def test_doi_cau_hinh_co_hieu_luc_ngay_va_ghi_nhat_ky(client):
    new_user("cauhinh1")
    new = {**DEFAULT, "max_failed_logins": 3, "lock_minutes": 60}
    assert client.put(URL, json=new, headers=ADMIN).json()["data"] == new
    assert client.put(URL, json=new, headers=ADMIN).status_code == 200  # không đổi gì thì không thêm nhật ký
    assert [login(client, "cauhinh1", "sai") for _ in range(3)] == [401] * 3
    assert login(client, "cauhinh1") == 423                             # khóa sau 3 lần thay vì 5
    logs = client.get("/api/v1/audit-logs?action=CONFIG_UPDATE", headers=ADMIN).json()["data"]
    assert len(logs) == 1
    assert logs[0]["old_value"] == {"max_failed_logins": 5, "lock_minutes": 15}
    assert logs[0]["new_value"] == {"max_failed_logins": 3, "lock_minutes": 60}
