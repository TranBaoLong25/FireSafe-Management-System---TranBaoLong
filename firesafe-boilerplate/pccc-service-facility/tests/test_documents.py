"""Hồ sơ PCCC, tài liệu, phiên bản tài liệu và phương án chữa cháy."""
API = "/api/v1"


def err(resp):
    """Lấy phần "error" của response lỗi."""
    return resp.json()["error"]


def get_doc(client, full, doc_id):
    return client.get(f"{API}/documents/{doc_id}", headers=full).json()["data"]


# ===== Tài liệu =============================================================
def test_document_with_file_gets_version_1(client, full, make_document):
    did = make_document(file_url="http://f/v1.pdf")
    doc = get_doc(client, full, did)
    assert doc["version"] == 1
    assert [v["version_no"] for v in doc["versions"]] == [1]


def test_document_without_file_has_no_history(client, full, make_document):
    doc = get_doc(client, full, make_document())
    assert doc["version"] == 1 and doc["versions"] == []


def test_cannot_send_version_directly(client, full, make_dossier, make_doc_type):
    r = client.post(f"{API}/documents", headers=full, json={
        "dossier_id": make_dossier(), "document_type_id": make_doc_type(),
        "title": "A", "version": 9})
    assert r.status_code == 400


def test_expiry_required_when_type_has_expiry(client, full, make_dossier, make_doc_type):
    body = {"dossier_id": make_dossier(), "document_type_id": make_doc_type(has_expiry=True), "title": "A"}
    r = client.post(f"{API}/documents", headers=full, json=body)
    assert r.status_code == 400 and "expiry_date" in err(r)["details"]
    r = client.post(f"{API}/documents", headers=full, json={**body, "expiry_date": "2027-01-01"})
    assert r.status_code == 201


def test_expiry_before_issue_400(client, full, make_dossier, make_doc_type):
    r = client.post(f"{API}/documents", headers=full, json={
        "dossier_id": make_dossier(), "document_type_id": make_doc_type(), "title": "A",
        "issue_date": "2026-12-01", "expiry_date": "2026-11-01"})
    assert r.status_code == 400


def test_cannot_update_file_info_or_dossier(client, full, make_document):
    did = make_document()
    for field, value in (("file_url", "x"), ("dossier_id", 1), ("version", 5)):
        r = client.patch(f"{API}/documents/{did}", headers=full, json={field: value})
        assert r.status_code == 400, field
    assert client.patch(f"{API}/documents/{did}", headers=full, json={"title": "Mới"}).status_code == 200


def test_filter_by_expiry(client, full, make_document):
    make_document(expiry_date="2026-12-31")
    make_document(expiry_date="2028-01-01")
    make_document()
    r = client.get(f"{API}/documents", headers=full, params={"expiry_date_to": "2027-01-01"})
    assert r.json()["meta"]["total"] == 1


# ===== Tải phiên bản mới ====================================================
def test_upload_new_version(client, full, make_document):
    did = make_document(file_url="http://f/v1.pdf")
    r = client.post(f"{API}/documents/{did}/versions", headers=full, json={
        "file_url": "http://f/v2.pdf", "file_name": "v2.pdf", "change_note": "Gia hạn"})
    assert r.status_code == 201
    doc = r.json()["data"]
    assert doc["version"] == 2 and doc["file_url"] == "http://f/v2.pdf"
    assert [v["version_no"] for v in doc["versions"]] == [1, 2]


def test_upload_first_file_on_empty_document(client, full, make_document):
    did = make_document()
    r = client.post(f"{API}/documents/{did}/versions", headers=full, json={"file_url": "http://f/a.pdf"})
    assert r.json()["data"]["version"] == 1


def test_upload_requires_file_url_and_existing_document(client, full, make_document):
    did = make_document()
    assert client.post(f"{API}/documents/{did}/versions", headers=full, json={}).status_code == 400
    assert client.post(f"{API}/documents/9999/versions", headers=full,
                       json={"file_url": "x"}).status_code == 404


# ===== Lịch sử phiên bản ====================================================
def test_cannot_create_future_or_duplicate_version(client, full, make_document):
    did = make_document(file_url="http://f/v1.pdf")
    body = {"document_id": did, "file_url": "http://f/x.pdf"}
    assert client.post(f"{API}/document-versions", headers=full, json={**body, "version_no": 3}).status_code == 400
    assert client.post(f"{API}/document-versions", headers=full, json={**body, "version_no": 1}).status_code == 409
    assert client.post(f"{API}/document-versions", headers=full, json={**body, "version_no": 0}).status_code == 400


def test_version_only_change_note_editable(client, full, make_document):
    did = make_document(file_url="http://f/v1.pdf")
    vid = get_doc(client, full, did)["versions"][0]["document_version_id"]
    assert client.patch(f"{API}/document-versions/{vid}", headers=full, json={"change_note": "ok"}).status_code == 200
    assert client.patch(f"{API}/document-versions/{vid}", headers=full, json={"file_url": "x"}).status_code == 400


def test_cannot_delete_current_version_only_old(client, full, make_document):
    did = make_document(file_url="http://f/v1.pdf")
    client.post(f"{API}/documents/{did}/versions", headers=full, json={"file_url": "http://f/v2.pdf"})
    v1, v2 = [v["document_version_id"] for v in get_doc(client, full, did)["versions"]]
    assert client.delete(f"{API}/document-versions/{v2}", headers=full).status_code == 409
    assert client.delete(f"{API}/document-versions/{v1}", headers=full).status_code == 200


def test_delete_document_removes_history(client, full, make_document):
    did = make_document(file_url="http://f/v1.pdf")
    vid = get_doc(client, full, did)["versions"][0]["document_version_id"]
    assert client.delete(f"{API}/documents/{did}", headers=full).status_code == 200
    assert client.get(f"{API}/document-versions/{vid}", headers=full).status_code == 404


# ===== Loại tài liệu ========================================================
def test_document_type_applicable_types_must_exist(client, full, make_type):
    tid = make_type()
    ok = client.post(f"{API}/document-types", headers=full, json={
        "code": "OK", "name": "OK", "applicable_facility_types": [tid]})
    assert ok.status_code == 201
    bad = client.post(f"{API}/document-types", headers=full, json={
        "code": "BAD", "name": "BAD", "applicable_facility_types": [tid, 9999]})
    assert bad.status_code == 400


def test_cannot_delete_document_type_in_use(client, full, make_dossier, make_doc_type, make_document):
    type_id = make_doc_type()
    make_document(document_type_id=type_id)
    assert client.delete(f"{API}/document-types/{type_id}", headers=full).status_code == 409


# ===== Phương án chữa cháy ==================================================
def test_plan_document_must_belong_to_same_facility(client, full, make_facility, make_dossier, make_document):
    f1, f2 = make_facility(), make_facility()
    doc_of_f1 = make_document(dossier_id=make_dossier(f1))
    body = {"plan_type": "facility", "document_id": doc_of_f1}
    assert client.post(f"{API}/fire-fighting-plans", headers=full, json={**body, "facility_id": f2}).status_code == 400
    assert client.post(f"{API}/fire-fighting-plans", headers=full, json={**body, "facility_id": f1}).status_code == 201


def test_plan_without_document_ok(client, full, make_facility):
    r = client.post(f"{API}/fire-fighting-plans", headers=full,
                    json={"facility_id": make_facility(), "plan_type": "police"})
    assert r.status_code == 201


def test_cannot_delete_document_attached_to_plan(client, full, make_facility, make_dossier, make_document):
    fid = make_facility()
    did = make_document(dossier_id=make_dossier(fid))
    client.post(f"{API}/fire-fighting-plans", headers=full,
                json={"facility_id": fid, "plan_type": "facility", "document_id": did})
    assert client.delete(f"{API}/documents/{did}", headers=full).status_code == 409


# ===== Hồ sơ PCCC ===========================================================
def test_dossier_progress_range(client, full, make_facility):
    r = client.post(f"{API}/dossiers", headers=full,
                    json={"facility_id": make_facility(), "completeness_percent": 101})
    assert r.status_code == 400


def test_dossier_detail_lists_documents(client, full, make_dossier, make_document):
    dossier = make_dossier()
    make_document(dossier_id=dossier)
    data = client.get(f"{API}/dossiers/{dossier}", headers=full).json()["data"]
    assert len(data["documents"]) == 1


def test_delete_dossier_blocked_when_document_in_plan(client, full, make_facility, make_dossier, make_document):
    fid = make_facility()
    dossier = make_dossier(fid)
    did = make_document(dossier_id=dossier)
    client.post(f"{API}/fire-fighting-plans", headers=full,
                json={"facility_id": fid, "plan_type": "facility", "document_id": did})
    assert client.delete(f"{API}/dossiers/{dossier}", headers=full).status_code == 409


def test_delete_dossier_removes_documents(client, full, make_dossier, make_document):
    dossier = make_dossier()
    did = make_document(dossier_id=dossier)
    assert client.delete(f"{API}/dossiers/{dossier}", headers=full).status_code == 200
    assert client.get(f"{API}/documents/{did}", headers=full).status_code == 404
