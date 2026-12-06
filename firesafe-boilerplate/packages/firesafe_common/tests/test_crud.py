"""Test gói dùng chung trên SQLite trong bộ nhớ (không cần Docker). Chạy: pytest packages/firesafe_common"""
import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field
from typing import Literal, Optional
from sqlalchemy import event, text
from sqlalchemy.pool import StaticPool

from firesafe_common import Auth, Database, create_app, crud_router, make_token

SECRET = "test-secret-it-nhat-32-ky-tu-xxxxxxxx"


class ParentIn(BaseModel):
    name: str = Field(min_length=1)


class ItemIn(BaseModel):
    code: str = Field(min_length=1, max_length=20)
    name: str
    status: Literal["A", "B"] = "A"
    qty: int = Field(0, ge=0)
    active: Optional[bool] = None


@pytest.fixture()
def client():
    db = Database("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    event.listen(db.engine, "connect", lambda con, _: con.execute("PRAGMA foreign_keys=ON"))
    with db.engine.begin() as c:
        c.execute(text("CREATE TABLE parents (id INTEGER PRIMARY KEY, name TEXT NOT NULL)"))
        c.execute(text("""CREATE TABLE items (id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'A' CHECK (status IN ('A','B')), qty INTEGER NOT NULL DEFAULT 0 CHECK (qty >= 0),
            active BOOLEAN, parent_id INTEGER REFERENCES parents(id) ON DELETE CASCADE)"""))
    auth = Auth(SECRET)
    routers = [
        crud_router(db, auth, path="/parents", table="parents", perm="item", create=ParentIn),
        crud_router(db, auth, path="/items", table="items", perm="item", create=ItemIn,
                    filterable=("status", "active", "parent_id"), order_by=("-qty", "code")),
        crud_router(db, auth, path="/hidden-items", table="items", perm="item", create=ItemIn, hide=("qty",)),
        crud_router(db, auth, path="/parents/{parent_id}/items", table="items", perm="item", create=ItemIn,
                    scope=("parent_id",), only=("list", "create")),
    ]
    return TestClient(create_app(title="test", db=db, routers=routers), raise_server_exceptions=False)


def H(**kw):
    return {"Authorization": f"Bearer {make_token(SECRET, **kw)}"}


ADMIN = H()
READER = H(roles=["VIEWER"], permissions=["item:read"])


def test_health(client):
    assert client.get("/health").json() == {"status": "ok", "service": "test", "db": "up"}


def test_chua_dang_nhap_401_token_sai_401(client):
    r = client.get("/api/v1/items")
    assert r.status_code == 401 and r.json()["error"]["code"] == "UNAUTHORIZED"
    assert client.get("/api/v1/items", headers={"Authorization": "Bearer abc"}).status_code == 401
    expired = {"Authorization": f"Bearer {make_token(SECRET, minutes=-1)}"}
    assert client.get("/api/v1/items", headers=expired).status_code == 401


def test_phan_quyen_doc_ghi(client):
    assert client.get("/api/v1/items", headers=READER).status_code == 200
    r = client.post("/api/v1/items", json={"code": "X", "name": "x"}, headers=READER)
    assert r.status_code == 403 and r.json()["error"]["code"] == "FORBIDDEN"
    assert client.post("/api/v1/items", json={"code": "X", "name": "x"}, headers=ADMIN).status_code == 201


def test_them_xem_sua_xoa(client):
    r = client.post("/api/v1/items", json={"code": "A1", "name": "Bình bột", "qty": 3}, headers=ADMIN)
    assert r.status_code == 201
    item = r.json()["data"]
    assert item["status"] == "A" and item["qty"] == 3
    assert client.get(f"/api/v1/items/{item['id']}", headers=ADMIN).json()["data"]["code"] == "A1"
    r = client.put(f"/api/v1/items/{item['id']}", json={"name": "Bình CO2"}, headers=ADMIN)
    assert r.json()["data"] == {**item, "name": "Bình CO2"}
    assert client.delete(f"/api/v1/items/{item['id']}", headers=ADMIN).status_code == 204
    assert client.get(f"/api/v1/items/{item['id']}", headers=ADMIN).status_code == 404


def test_du_lieu_sai_400_co_chi_tiet(client):
    r = client.post("/api/v1/items", json={"code": "", "status": "Z", "qty": -1}, headers=ADMIN)
    assert r.status_code == 400
    err = r.json()["error"]
    assert err["code"] == "VALIDATION_ERROR"
    assert {d["field"] for d in err["details"]} == {"code", "name", "status", "qty"}
    r = client.put("/api/v1/items/1", json={"qty": -5}, headers=ADMIN)
    assert r.status_code == 400


def test_trung_ma_409(client):
    client.post("/api/v1/items", json={"code": "T", "name": "t"}, headers=ADMIN)
    r = client.post("/api/v1/items", json={"code": "T", "name": "t2"}, headers=ADMIN)
    assert r.status_code == 409 and r.json()["error"]["code"] == "CONFLICT"


def test_phan_trang_va_sap_xep(client):
    for i in range(5):
        client.post("/api/v1/items", json={"code": f"P{i}", "name": "p", "qty": i}, headers=ADMIN)
    r = client.get("/api/v1/items?page=2&limit=2", headers=ADMIN).json()
    assert r["meta"] == {"page": 2, "limit": 2, "total": 5}
    assert [x["qty"] for x in r["data"]] == [2, 1]
    assert client.get("/api/v1/items?limit=101", headers=ADMIN).status_code == 400
    assert client.get("/api/v1/items?page=0", headers=ADMIN).status_code == 400


def test_loc_du_lieu(client):
    client.post("/api/v1/items", json={"code": "L1", "name": "a", "status": "B", "active": True}, headers=ADMIN)
    client.post("/api/v1/items", json={"code": "L2", "name": "b", "active": False}, headers=ADMIN)
    assert client.get("/api/v1/items?status=B", headers=ADMIN).json()["meta"]["total"] == 1
    assert client.get("/api/v1/items?active=false", headers=ADMIN).json()["data"][0]["code"] == "L2"
    assert client.get("/api/v1/items?name=a", headers=ADMIN).json()["meta"]["total"] == 2  # cột không cho lọc: bỏ qua
    assert client.get("/api/v1/items?active=maybe", headers=ADMIN).status_code == 400


def test_khong_tim_thay_404(client):
    assert client.get("/api/v1/items/999", headers=ADMIN).status_code == 404
    assert client.get("/api/v1/items/abc", headers=ADMIN).status_code == 404
    assert client.put("/api/v1/items/999", json={"name": "x"}, headers=ADMIN).status_code == 404
    assert client.delete("/api/v1/items/999", headers=ADMIN).status_code == 404
    r = client.get("/api/v1/khong-co", headers=ADMIN)
    assert r.status_code == 404 and r.json()["error"]["code"] == "NOT_FOUND"


def test_sua_khong_gui_gi_400(client):
    item = client.post("/api/v1/items", json={"code": "E", "name": "e"}, headers=ADMIN).json()["data"]
    assert client.put(f"/api/v1/items/{item['id']}", json={}, headers=ADMIN).status_code == 400


def test_route_long_ep_cot_cha(client):
    p = client.post("/api/v1/parents", json={"name": "Cha"}, headers=ADMIN).json()["data"]
    r = client.post(f"/api/v1/parents/{p['id']}/items", json={"code": "C1", "name": "con"}, headers=ADMIN)
    assert r.status_code == 201 and r.json()["data"]["parent_id"] == p["id"]
    client.post("/api/v1/items", json={"code": "C2", "name": "khác"}, headers=ADMIN)
    assert client.get(f"/api/v1/parents/{p['id']}/items", headers=ADMIN).json()["meta"]["total"] == 1
    r = client.post("/api/v1/parents/999/items", json={"code": "C3", "name": "x"}, headers=ADMIN)
    assert r.status_code == 409 and r.json()["error"]["code"] == "REFERENCE_ERROR"


def test_health_csdl_hong_503():
    db = Database("sqlite:////khong/ton/tai/x.db")
    c = TestClient(create_app(title="t", db=db, routers=[]))
    r = c.get("/health")
    assert r.status_code == 503 and r.json()["db"] == "down"


def test_an_cot_khong_tra_ra(client):
    r = client.post("/api/v1/hidden-items", json={"code": "H", "name": "h", "qty": 9}, headers=ADMIN)
    assert r.status_code == 201 and "qty" not in r.json()["data"]
    item_id = r.json()["data"]["id"]
    assert "qty" not in client.get(f"/api/v1/hidden-items/{item_id}", headers=ADMIN).json()["data"]
    assert "qty" not in client.get("/api/v1/hidden-items", headers=ADMIN).json()["data"][0]
    assert "qty" not in client.put(f"/api/v1/hidden-items/{item_id}", json={"name": "x"}, headers=ADMIN).json()["data"]
