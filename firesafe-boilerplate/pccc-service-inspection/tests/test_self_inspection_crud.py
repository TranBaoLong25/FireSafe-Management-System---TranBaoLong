"""CRUD tự kiểm tra – nhánh feature/inspection-self.  Chạy: pytest -m crud -v"""
import pytest

from .conftest import API

pytestmark = pytest.mark.crud


def err(resp):
    return resp.json()["error"]


# ---------------------------------------------------------------- tạo
def test_create_self_inspection(client, full, make_template, make_parent):
    tpl = make_template()
    iid = make_parent("SELF", facility_id=3)
    r = client.post(f"{API}/self-inspections", headers=full, json={
        "inspection_id": iid, "code": "TKT-001", "template_id": tpl["template_id"],
        "inspector_user_id": 7, "period": "2026-Q4", "note": "Kiểm tra quý 4",
    })
    assert r.status_code == 201
    data = r.json()["data"]
    assert data["inspection_id"] == iid
    assert data["code"] == "TKT-001"
    assert data["submitted_at"] is None


def test_parent_starts_as_draft(client, full, make_parent):
    iid = make_parent("SELF")
    r = client.get(f"{API}/inspections/{iid}", headers=full)
    assert r.json()["data"]["status"] == "DRAFT"


def test_create_missing_required_fields(client, full, make_parent):
    iid = make_parent("SELF")
    r = client.post(f"{API}/self-inspections", headers=full, json={"inspection_id": iid})
    assert r.status_code == 400
    assert err(r)["code"] == "VALIDATION_ERROR"
    assert {"code", "template_id", "inspector_user_id"} <= set(err(r)["details"])


def test_create_with_unknown_template(client, full, make_parent):
    iid = make_parent("SELF")
    r = client.post(f"{API}/self-inspections", headers=full, json={
        "inspection_id": iid, "code": "X", "template_id": 9999, "inspector_user_id": 1})
    assert r.status_code == 400
    assert "template_id" in err(r)["details"]


def test_create_rejects_official_template(client, full, make_template, make_parent):
    tpl = make_template(kind="OFFICIAL")
    iid = make_parent("SELF")
    r = client.post(f"{API}/self-inspections", headers=full, json={
        "inspection_id": iid, "code": "X", "template_id": tpl["template_id"],
        "inspector_user_id": 1})
    assert r.status_code == 400
    assert "template_id" in err(r)["details"]


def test_create_rejects_official_parent(client, full, make_template, make_parent):
    tpl = make_template()
    iid = make_parent("OFFICIAL")
    r = client.post(f"{API}/self-inspections", headers=full, json={
        "inspection_id": iid, "code": "X", "template_id": tpl["template_id"],
        "inspector_user_id": 1})
    assert r.status_code == 400
    assert "inspection_id" in err(r)["details"]


def test_duplicate_code_conflict(client, full, make_template, make_self, make_parent):
    tpl = make_template()
    make_self(tpl["template_id"], code="TKT-DUP")
    iid2 = make_parent("SELF", facility_id=2)
    r = client.post(f"{API}/self-inspections", headers=full, json={
        "inspection_id": iid2, "code": "TKT-DUP", "template_id": tpl["template_id"],
        "inspector_user_id": 1})
    assert r.status_code == 409
    assert err(r)["code"] == "CONFLICT"


# ---------------------------------------------------------------- đọc
def test_get_detail_includes_parent(client, full, make_template, make_self):
    tpl = make_template()
    iid = make_self(tpl["template_id"], facility_id=5)
    r = client.get(f"{API}/self-inspections/{iid}", headers=full)
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["inspection"]["facility_id"] == 5
    assert data["inspection"]["inspection_kind"] == "SELF"


def test_get_not_found(client, full):
    r = client.get(f"{API}/self-inspections/9999", headers=full)
    assert r.status_code == 404
    assert err(r)["code"] == "NOT_FOUND"


def test_list_filter_and_pagination(client, full, make_template, make_self):
    tpl = make_template()
    for facility in (1, 1, 2):
        make_self(tpl["template_id"], facility_id=facility)

    r = client.get(f"{API}/self-inspections?facility_id=1", headers=full)
    assert r.json()["meta"]["total"] == 2

    r = client.get(f"{API}/self-inspections?status=DRAFT", headers=full)
    assert r.json()["meta"]["total"] == 3

    r = client.get(f"{API}/self-inspections?limit=2&page=2", headers=full)
    body = r.json()
    assert len(body["data"]) == 1
    assert body["meta"]["total_pages"] == 2


def test_list_search_by_code(client, full, make_template, make_self):
    tpl = make_template()
    make_self(tpl["template_id"], code="ABC-111")
    make_self(tpl["template_id"], code="XYZ-222")
    r = client.get(f"{API}/self-inspections?q=abc", headers=full)
    assert [d["code"] for d in r.json()["data"]] == ["ABC-111"]


def test_list_invalid_filter_value(client, full):
    r = client.get(f"{API}/self-inspections?facility_id=abc", headers=full)
    assert r.status_code == 400


# ---------------------------------------------------------------- sửa / xóa
def test_update_note(client, full, make_template, make_self):
    tpl = make_template()
    iid = make_self(tpl["template_id"])
    r = client.put(f"{API}/self-inspections/{iid}", headers=full, json={"note": "Đã cập nhật"})
    assert r.status_code == 200
    assert r.json()["data"]["note"] == "Đã cập nhật"


def test_cannot_change_inspection_id(client, full, make_template, make_self):
    tpl = make_template()
    iid = make_self(tpl["template_id"])
    r = client.put(f"{API}/self-inspections/{iid}", headers=full, json={"inspection_id": 999})
    assert r.status_code == 400
    assert "inspection_id" in err(r)["details"]


def test_delete_self_inspection(client, full, make_template, make_self):
    tpl = make_template()
    iid = make_self(tpl["template_id"])
    assert client.delete(f"{API}/self-inspections/{iid}", headers=full).status_code == 200
    assert client.get(f"{API}/self-inspections/{iid}", headers=full).status_code == 404


def test_delete_parent_cascades(client, full, make_template, make_self, answer):
    tpl = make_template()
    iid = make_self(tpl["template_id"])
    assert answer(iid, tpl["item_ids"][0], "PASS").status_code == 201

    assert client.delete(f"{API}/inspections/{iid}", headers=full).status_code == 200
    assert client.get(f"{API}/self-inspections/{iid}", headers=full).status_code == 404
    r = client.get(f"{API}/inspection-result-items?inspection_id={iid}", headers=full)
    assert r.json()["meta"]["total"] == 0


# ---------------------------------------------------------------- kết quả tiêu chí
def test_result_item_crud(client, full, make_template, make_self, answer):
    tpl = make_template()
    iid = make_self(tpl["template_id"])
    item = tpl["item_ids"][0]

    r = answer(iid, item, "PASS")
    assert r.status_code == 201
    rid = r.json()["data"]["result_item_id"]

    r = client.get(f"{API}/inspection-result-items?inspection_id={iid}", headers=full)
    assert r.json()["meta"]["total"] == 1

    r = client.put(f"{API}/inspection-result-items/{rid}", headers=full,
                   json={"result": "NOT_APPLICABLE"})
    assert r.status_code == 200
    assert r.json()["data"]["result"] == "NOT_APPLICABLE"

    assert client.delete(f"{API}/inspection-result-items/{rid}", headers=full).status_code == 200
    assert client.get(f"{API}/inspection-result-items/{rid}", headers=full).status_code == 404


def test_result_item_invalid_enum(make_template, make_self, answer):
    tpl = make_template()
    iid = make_self(tpl["template_id"])
    r = answer(iid, tpl["item_ids"][0], "MAYBE")
    assert r.status_code == 400
    assert "result" in err(r)["details"]


def test_result_item_duplicate_conflict(make_template, make_self, answer):
    tpl = make_template()
    iid = make_self(tpl["template_id"])
    assert answer(iid, tpl["item_ids"][0], "PASS").status_code == 201
    assert answer(iid, tpl["item_ids"][0], "PASS").status_code == 409


def test_result_item_from_other_template_rejected(make_template, make_self, answer):
    tpl_a, tpl_b = make_template(), make_template()
    iid = make_self(tpl_a["template_id"])
    r = answer(iid, tpl_b["item_ids"][0], "PASS")
    assert r.status_code == 400
    assert "template_item_id" in err(r)["details"]


# ---------------------------------------------------------------- xác thực
def test_requires_token(client):
    r = client.get(f"{API}/self-inspections")
    assert r.status_code == 401
    assert err(r)["code"] == "UNAUTHORIZED"


def test_rejects_token_with_wrong_secret(client):
    import jwt
    bad = jwt.encode({"sub": "1", "permissions": ["self_inspection:read"]}, "sai-khoa",
                     algorithm="HS256")
    r = client.get(f"{API}/self-inspections", headers={"Authorization": f"Bearer {bad}"})
    assert r.status_code == 401


def test_read_only_cannot_write(client, headers):
    r = client.post(f"{API}/self-inspections", headers=headers("self_inspection:read"), json={})
    assert r.status_code == 403
    assert err(r)["code"] == "FORBIDDEN"


def test_read_permission_can_list(client, headers):
    r = client.get(f"{API}/self-inspections", headers=headers("self_inspection:read"))
    assert r.status_code == 200


def test_health_is_public(client):
    assert client.get("/health").status_code == 200


def test_swagger_is_available(client):
    assert client.get("/docs").status_code == 200
    spec = client.get("/openapi.json").json()
    assert "/api/v1/self-inspections/{item_id}/submit" in spec["paths"]
