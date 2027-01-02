"""T5-03 – vai trò, quyền và phân quyền theo vai trò (RBAC)."""
from pathlib import Path

from sqlalchemy import text

from app.core.database import db
from tests.conftest import auth, new_user

ADMIN = auth()


def perms_of(role):
    with db.engine.begin() as c:
        return set(c.execute(text("SELECT p.code FROM roles r JOIN role_permissions USING (role_id) "
                                  "JOIN permissions p USING (permission_id) WHERE r.code = :r"), {"r": role}).scalars())


def test_5_vai_tro_co_san(client):
    codes = [r["code"] for r in client.get("/api/v1/roles", headers=ADMIN).json()["data"]]
    assert codes == ["ADMIN", "FACILITY_OWNER", "INSPECTOR", "MANAGER", "VIEWER"]


def test_quyen_theo_vai_tro_trong_du_lieu_co_san(client):
    with db.engine.begin() as c:
        all_perms = set(c.execute(text("SELECT code FROM permissions")).scalars())
    assert perms_of("ADMIN") == all_perms
    assert all(p.endswith(":read") for p in perms_of("VIEWER"))
    owner = perms_of("FACILITY_OWNER")
    assert {"self_inspection:write", "remediation:write", "catalog:read"} <= owner
    assert not {"inspection:write", "violation:write", "user:read"} & owner
    assert "inspection:approve" in perms_of("MANAGER") and "inspection:approve" not in perms_of("INSPECTOR")


def test_phan_quyen_dung_nguoi(client):
    assert "equipment:update_status" in perms_of("ADMIN") & perms_of("INSPECTOR")
    for role in ("MANAGER", "VIEWER"):
        assert not {"user:read", "audit:read", "equipment:update_status"} & perms_of(role)
        assert "facility:read" in perms_of(role)
    assert [r for r in ("ADMIN", "MANAGER", "INSPECTOR", "FACILITY_OWNER", "VIEWER") if "system_config:write" in perms_of(r)] == ["ADMIN"]


def test_file_sql_tuan_9_chay_lai_duoc(client):
    sql = (Path(__file__).resolve().parents[1] / "db" / "init" / "03_tuan9.sql").read_text(encoding="utf-8")
    with db.engine.begin() as c:
        c.connection.dbapi_connection.cursor().execute(sql)


def test_quyen_cac_service_khac_can_deu_co(client):
    need = {"facility:write", "equipment:write", "equipment_type:write", "checklist:write", "safety:write",
            "self_inspection:write", "inspection:write", "finding:write", "violation:write", "incident:write"}
    assert need <= perms_of("ADMIN")


def test_them_vai_tro_va_dat_quyen(client):
    r = client.post("/api/v1/roles", json={"code": "THANH_TRA", "name": "Thanh tra"}, headers=ADMIN)
    assert r.status_code == 201
    rid = r.json()["data"]["role_id"]
    url = f"/api/v1/roles/{rid}/permissions"
    assert client.put(url, json={"permission_codes": ["facility:read", "inspection:read"]}, headers=ADMIN).status_code == 200
    assert client.get(url, headers=ADMIN).json()["data"] == ["facility:read", "inspection:read"]
    r = client.put(url, json={"permission_codes": ["facility:read", "khong:co"]}, headers=ADMIN)
    assert r.status_code == 400
    assert client.get(url, headers=ADMIN).json()["data"] == ["facility:read", "inspection:read"]  # lỗi thì không đổi
    assert client.post("/api/v1/roles", json={"code": "thuong", "name": "x"}, headers=ADMIN).status_code == 400


def test_danh_sach_quyen_loc_theo_module(client):
    r = client.get("/api/v1/permissions?module=catalog", headers=ADMIN).json()
    assert {p["code"] for p in r["data"]} == {"catalog:read", "catalog:write"}


def test_token_mang_quyen_moi_sau_khi_doi(client):
    new_user("thanhtra1", role="THANH_TRA")
    d = client.post("/api/v1/auth/login", json={"username": "thanhtra1", "password": "CanBo@2026"}).json()["data"]
    assert d["roles"] == ["THANH_TRA"] and d["permissions"] == ["facility:read", "inspection:read"]


def test_chi_co_quyen_role_write_moi_sua_vai_tro(client):
    viewer = auth(["VIEWER"], ["role:read"])
    assert client.get("/api/v1/roles", headers=viewer).status_code == 200
    assert client.post("/api/v1/roles", json={"code": "X", "name": "x"}, headers=viewer).status_code == 403
