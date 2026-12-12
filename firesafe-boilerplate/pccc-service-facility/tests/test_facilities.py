"""CRUD, phân quyền và quy tắc của nhóm Cơ sở / Chủ sở hữu / Người liên hệ."""
API = "/api/v1"


def err(resp):
    """Lấy phần "error" của response lỗi."""
    return resp.json()["error"]


# ===== Phân quyền ============================================================
def test_no_token_401(client):
    r = client.get(f"{API}/facilities")
    assert r.status_code == 401
    assert err(r)["code"] == "UNAUTHORIZED"


def test_read_only_cannot_write_403(client, headers):
    r = client.post(f"{API}/facility-types", headers=headers("facility:read"),
                    json={"code": "X", "name": "X"})
    assert r.status_code == 403
    assert err(r)["code"] == "FORBIDDEN"


def test_wrong_secret_401(client):
    import jwt
    bad = jwt.encode({"permissions": ["facility:read"]}, "khac", algorithm="HS256")
    r = client.get(f"{API}/facilities", headers={"Authorization": f"Bearer {bad}"})
    assert r.status_code == 401


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


# ===== Cơ sở: tạo và kiểm tra dữ liệu ======================================
def test_risk_level_taken_from_facility_type(client, full, make_type, make_facility):
    fid = make_facility(facility_type_id=make_type("high"))
    assert client.get(f"{API}/facilities/{fid}", headers=full).json()["data"]["risk_level"] == "high"


def test_explicit_risk_level_kept(client, full, make_type, make_facility):
    fid = make_facility(facility_type_id=make_type("high"), risk_level="low")
    assert client.get(f"{API}/facilities/{fid}", headers=full).json()["data"]["risk_level"] == "low"


def test_risk_level_defaults_to_low(client, full, make_facility):
    fid = make_facility()
    assert client.get(f"{API}/facilities/{fid}", headers=full).json()["data"]["risk_level"] == "low"


def test_duplicate_code_409(client, full, make_type):
    tid = make_type()
    body = {"code": "TRUNG", "name": "A", "facility_type_id": tid}
    assert client.post(f"{API}/facilities", headers=full, json=body).status_code == 201
    r = client.post(f"{API}/facilities", headers=full, json=body)
    assert r.status_code == 409
    assert err(r)["code"] == "CONFLICT"


def test_unknown_facility_type_400(client, full):
    r = client.post(f"{API}/facilities", headers=full,
                    json={"code": "A", "name": "A", "facility_type_id": 9999})
    assert r.status_code == 400
    assert "facility_type_id" in err(r)["details"]


def test_invalid_values_400(client, full, make_type):
    tid = make_type()
    base = {"code": "A", "name": "A", "facility_type_id": tid}
    assert client.post(f"{API}/facilities", headers=full, json={**base, "latitude": 100}).status_code == 400
    assert client.post(f"{API}/facilities", headers=full, json={**base, "floors": -1}).status_code == 400
    assert client.post(f"{API}/facilities", headers=full, json={**base, "risk_level": "cao"}).status_code == 400
    assert client.post(f"{API}/facilities", headers=full, json={**base, "la_gi": 1}).status_code == 400
    assert client.post(f"{API}/facilities", headers=full, json={"name": "thiếu code"}).status_code == 400


def test_not_found_404(client, full):
    r = client.get(f"{API}/facilities/9999", headers=full)
    assert r.status_code == 404
    assert err(r)["code"] == "NOT_FOUND"


# ===== Cơ sở: danh sách, cập nhật, xóa ======================================
def test_list_filter_search_paginate(client, full, make_type, make_facility):
    tid = make_type()
    for i in range(3):
        make_facility(facility_type_id=tid, name=f"Xưởng {i}", province_code="79")
    make_facility(name="Kho lạnh", province_code="01")

    r = client.get(f"{API}/facilities", headers=full, params={"province_code": "79"})
    assert r.json()["meta"]["total"] == 3
    r = client.get(f"{API}/facilities", headers=full, params={"q": "kho"})
    assert [x["name"] for x in r.json()["data"]] == ["Kho lạnh"]
    r = client.get(f"{API}/facilities", headers=full, params={"limit": 2, "page": 2})
    meta = r.json()["meta"]
    assert (meta["total"], meta["total_pages"], len(r.json()["data"])) == (4, 2, 2)


def test_search_percent_is_literal(client, full, make_facility):
    make_facility(name="Xưởng A")
    r = client.get(f"{API}/facilities", headers=full, params={"q": "%"})
    assert r.json()["meta"]["total"] == 0


def test_bad_sort_400(client, full):
    assert client.get(f"{API}/facilities", headers=full, params={"sort": "khong_co"}).status_code == 400


def test_update_put_and_patch(client, full, make_facility):
    fid = make_facility()
    assert client.patch(f"{API}/facilities/{fid}", headers=full, json={"name": "Mới"}).json()["data"]["name"] == "Mới"
    assert client.put(f"{API}/facilities/{fid}", headers=full, json={"status": "closed"}).json()["data"]["status"] == "closed"


def test_update_null_on_required_field_400(client, full, make_facility):
    fid = make_facility()
    r = client.patch(f"{API}/facilities/{fid}", headers=full, json={"name": None})
    assert r.status_code == 400
    assert "name" in err(r)["details"]


def test_detail_contains_related(client, full, post, make_facility):
    fid = make_facility()
    post("facility-contacts", facility_id=fid, full_name="Nguyễn Văn A")
    post("facility-owners", facility_id=fid, owner_user_id=5, role="owner")
    data = client.get(f"{API}/facilities/{fid}", headers=full).json()["data"]
    assert data["facility_type"]["facility_type_id"] == data["facility_type_id"]
    assert len(data["contacts"]) == 1 and len(data["owners"]) == 1
    assert data["dossiers"] == [] and data["fire_fighting_plans"] == []


def test_delete_facility_cascades_children(client, full, post, make_facility):
    fid = make_facility()
    cid = post("facility-contacts", facility_id=fid, full_name="A")["contact_id"]
    assert client.delete(f"{API}/facilities/{fid}", headers=full).status_code == 200
    assert client.get(f"{API}/facilities/{fid}", headers=full).status_code == 404
    assert client.get(f"{API}/facility-contacts/{cid}", headers=full).status_code == 404


# ===== Danh mục / tổ chức: chặn xóa khi đang dùng ===========================
def test_cannot_delete_facility_type_in_use(client, full, make_type, make_facility):
    tid = make_type()
    make_facility(facility_type_id=tid)
    assert client.delete(f"{API}/facility-types/{tid}", headers=full).status_code == 409


def test_cannot_delete_organization_in_use(client, full, post, make_facility):
    org = post("organizations", name="Công ty A")["organization_id"]
    post("facility-owners", facility_id=make_facility(), organization_id=org, role="owner")
    assert client.delete(f"{API}/organizations/{org}", headers=full).status_code == 409


def test_can_delete_unused_organization(client, full, post):
    org = post("organizations", name="Công ty B")["organization_id"]
    assert client.delete(f"{API}/organizations/{org}", headers=full).status_code == 200


def test_duplicate_tax_code_409(client, full, post):
    post("organizations", name="A", tax_code="0101")
    r = client.post(f"{API}/organizations", headers=full, json={"name": "B", "tax_code": "0101"})
    assert r.status_code == 409


# ===== Chủ sở hữu ===========================================================
def test_owner_needs_organization_or_user(client, full, make_facility):
    r = client.post(f"{API}/facility-owners", headers=full,
                    json={"facility_id": make_facility(), "role": "owner"})
    assert r.status_code == 400


def test_owner_to_date_before_from_date(client, full, make_facility):
    r = client.post(f"{API}/facility-owners", headers=full, json={
        "facility_id": make_facility(), "owner_user_id": 1, "role": "owner",
        "from_date": "2026-12-01", "to_date": "2026-11-01"})
    assert r.status_code == 400
    assert "to_date" in err(r)["details"]


def test_owner_cannot_change_facility(client, full, post, make_facility):
    oid = post("facility-owners", facility_id=make_facility(), owner_user_id=1,
               role="owner")["facility_owner_id"]
    r = client.patch(f"{API}/facility-owners/{oid}", headers=full, json={"facility_id": 1})
    assert r.status_code == 400


# ===== Người liên hệ ========================================================
def test_only_one_primary_contact(client, full, post, make_facility):
    fid = make_facility()
    c1 = post("facility-contacts", facility_id=fid, full_name="A", is_primary=True)["contact_id"]
    c2 = post("facility-contacts", facility_id=fid, full_name="B", is_primary=True)["contact_id"]
    primary = lambda cid: client.get(f"{API}/facility-contacts/{cid}", headers=full).json()["data"]["is_primary"]
    assert (primary(c1), primary(c2)) == (False, True)

    client.patch(f"{API}/facility-contacts/{c1}", headers=full, json={"is_primary": True})
    assert (primary(c1), primary(c2)) == (True, False)


def test_primary_contact_is_per_facility(client, full, post, make_facility):
    c1 = post("facility-contacts", facility_id=make_facility(), full_name="A", is_primary=True)["contact_id"]
    post("facility-contacts", facility_id=make_facility(), full_name="B", is_primary=True)
    assert client.get(f"{API}/facility-contacts/{c1}", headers=full).json()["data"]["is_primary"] is True
