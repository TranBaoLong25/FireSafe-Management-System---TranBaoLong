"""Xóa mềm, nhật ký thay đổi, phạm vi chủ cơ sở, tải file và bảng phân quyền."""
import pytest

from app.errors import NotFoundError
from app.services import file_storage

API = "/api/v1"
# Quyền của chủ cơ sở (vai trò REPRESENTATIVE)
OWNER_PERMISSIONS = ["facility:read", "dossier:read", "dossier:write", "audit:read"]
PDF = b"%PDF-1.4 noi dung thu"
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 20


def upload(client, headers, document_id, name="giay-phep.pdf", content=PDF, **form):
    return client.post(f"{API}/documents/{document_id}/files", headers=headers,
                       files={"file": (name, content, "application/octet-stream")}, data=form)


def trash(client, headers, resource):
    r = client.get(f"{API}/{resource}", headers=headers, params={"only_deleted": "true"})
    assert r.status_code == 200, r.json()
    return r.json()["data"]


# ===== Xóa mềm / khôi phục ===================================================
def test_delete_facility_is_soft_and_restorable(client, full, make_facility):
    fid = make_facility()
    assert client.delete(f"{API}/facilities/{fid}", headers=full).status_code == 200
    assert client.get(f"{API}/facilities/{fid}", headers=full).status_code == 404
    assert fid not in [f["facility_id"] for f in client.get(f"{API}/facilities", headers=full).json()["data"]]

    deleted = trash(client, full, "facilities")
    assert [f["facility_id"] for f in deleted] == [fid]
    assert deleted[0]["deleted_at"] is not None and deleted[0]["deleted_by"] == 1

    r = client.post(f"{API}/facilities/{fid}/restore", headers=full)
    assert r.status_code == 200 and r.json()["data"]["deleted_at"] is None
    assert client.get(f"{API}/facilities/{fid}", headers=full).status_code == 200
    assert trash(client, full, "facilities") == []


def test_deleting_facility_hides_dossier_and_document_until_restored(
        client, full, make_facility, make_dossier, make_document):
    fid = make_facility()
    dossier = make_dossier(fid)
    did = make_document(dossier_id=dossier)
    client.delete(f"{API}/facilities/{fid}", headers=full)

    assert client.get(f"{API}/dossiers/{dossier}", headers=full).status_code == 404
    assert client.get(f"{API}/documents/{did}", headers=full).status_code == 404
    assert client.get(f"{API}/documents", headers=full).json()["data"] == []
    # hồ sơ chưa bị xóa riêng nên không nằm trong thùng rác hồ sơ
    assert trash(client, full, "dossiers") == []

    client.post(f"{API}/facilities/{fid}/restore", headers=full)
    assert client.get(f"{API}/documents/{did}", headers=full).status_code == 200


def test_restore_child_needs_parent_restored_first(client, full, make_dossier, make_document):
    dossier = make_dossier()
    did = make_document(dossier_id=dossier)
    client.delete(f"{API}/documents/{did}", headers=full)
    client.delete(f"{API}/dossiers/{dossier}", headers=full)

    assert client.post(f"{API}/documents/{did}/restore", headers=full).status_code == 404
    assert client.post(f"{API}/dossiers/{dossier}/restore", headers=full).status_code == 200
    assert client.post(f"{API}/documents/{did}/restore", headers=full).status_code == 200
    assert client.get(f"{API}/documents/{did}", headers=full).status_code == 200


def test_cannot_delete_twice_or_restore_live_record(client, full, make_facility):
    fid = make_facility()
    assert client.post(f"{API}/facilities/{fid}/restore", headers=full).status_code == 404
    client.delete(f"{API}/facilities/{fid}", headers=full)
    assert client.delete(f"{API}/facilities/{fid}", headers=full).status_code == 404


def test_deleted_facility_code_stays_reserved(client, full, make_type, make_facility):
    tid = make_type()
    fid = make_facility(tid, code="GIU-MA")
    client.delete(f"{API}/facilities/{fid}", headers=full)
    r = client.post(f"{API}/facilities", headers=full,
                    json={"code": "GIU-MA", "name": "Trùng", "facility_type_id": tid})
    assert r.status_code == 409


def test_delete_and_restore_need_their_own_permissions(client, headers, make_facility):
    fid = make_facility()
    no_delete = headers("facility:read", "facility:write")
    assert client.delete(f"{API}/facilities/{fid}", headers=no_delete).status_code == 403

    can_delete = headers("facility:read", "facility:delete")
    assert client.delete(f"{API}/facilities/{fid}", headers=can_delete).status_code == 200
    assert client.post(f"{API}/facilities/{fid}/restore", headers=can_delete).status_code == 403
    r = client.get(f"{API}/facilities", headers=can_delete, params={"only_deleted": "true"})
    assert r.status_code == 403


# ===== Nhật ký thay đổi ======================================================
def test_history_records_create_update_delete_restore(client, full, make_facility):
    fid = make_facility()
    old_name = client.get(f"{API}/facilities/{fid}", headers=full).json()["data"]["name"]
    client.patch(f"{API}/facilities/{fid}", headers=full, json={"name": "Tên mới"})
    client.delete(f"{API}/facilities/{fid}", headers=full)
    client.post(f"{API}/facilities/{fid}/restore", headers=full)

    r = client.get(f"{API}/facilities/{fid}/history", headers=full)
    assert r.status_code == 200
    logs = r.json()["data"]
    assert [x["action"] for x in logs] == ["RESTORE", "DELETE", "UPDATE", "CREATE"]  # mới nhất trước
    assert all(x["actor_id"] == 1 and x["facility_id"] == fid for x in logs)
    update = next(x for x in logs if x["action"] == "UPDATE")
    assert update["changes"] == {"name": [old_name, "Tên mới"]}


def test_update_without_change_writes_no_log(client, full, make_facility):
    fid = make_facility()
    name = client.get(f"{API}/facilities/{fid}", headers=full).json()["data"]["name"]
    client.patch(f"{API}/facilities/{fid}", headers=full, json={"name": name})
    logs = client.get(f"{API}/facilities/{fid}/history", headers=full).json()["data"]
    assert [x["action"] for x in logs] == ["CREATE"]


def test_history_covers_dossier_and_document(client, full, make_facility, make_dossier, make_document):
    fid = make_facility()
    did = make_document(dossier_id=make_dossier(fid))
    upload(client, full, did)
    logs = client.get(f"{API}/facilities/{fid}/history", headers=full).json()["data"]
    kinds = {(x["entity_type"], x["action"]) for x in logs}
    assert {("facility", "CREATE"), ("dossier", "CREATE"), ("document", "CREATE"),
            ("document", "UPLOAD")} <= kinds

    only_docs = client.get(f"{API}/facilities/{fid}/history", headers=full,
                           params={"entity_type": "document"}).json()["data"]
    assert only_docs and all(x["entity_type"] == "document" for x in only_docs)


def test_hard_delete_keeps_snapshot_in_log(client, full, make_facility, post):
    fid = make_facility()
    cid = post("facility-contacts", facility_id=fid, full_name="Nguyễn Văn A")["contact_id"]
    client.delete(f"{API}/facility-contacts/{cid}", headers=full)
    logs = client.get(f"{API}/facilities/{fid}/history", headers=full,
                      params={"entity_type": "facility_contact", "action": "DELETE"}).json()["data"]
    assert len(logs) == 1 and logs[0]["changes"]["full_name"] == "Nguyễn Văn A"


def test_audit_log_needs_permission_and_is_read_only(client, headers, full, make_facility):
    fid = make_facility()
    assert client.get(f"{API}/audit-logs", headers=headers("facility:read")).status_code == 403
    assert client.get(f"{API}/facilities/{fid}/history", headers=headers("facility:read")).status_code == 403
    assert client.get(f"{API}/audit-logs", headers=full).status_code == 200
    assert client.post(f"{API}/audit-logs", headers=full, json={}).status_code == 405


def test_history_of_unknown_facility_is_404(client, full):
    assert client.get(f"{API}/facilities/999/history", headers=full).status_code == 404


# ===== Chủ cơ sở chỉ thấy cơ sở của mình ====================================
@pytest.fixture()
def two_owners(client, full, post, make_facility, make_dossier, make_document, as_user):
    """Hai cơ sở: f1 của người dùng 7, f2 của người dùng 8; mỗi cơ sở một hồ sơ, một tài liệu."""
    f1, f2 = make_facility(), make_facility()
    post("facility-owners", facility_id=f1, owner_user_id=7, role="owner")
    post("facility-owners", facility_id=f2, owner_user_id=8, role="owner")
    d1, d2 = make_dossier(f1), make_dossier(f2)
    return {
        "f1": f1, "f2": f2, "d1": d1, "d2": d2,
        "doc1": make_document(dossier_id=d1), "doc2": make_document(dossier_id=d2),
        "rep": as_user(7, ["REPRESENTATIVE"], *OWNER_PERMISSIONS),
    }


def test_owner_sees_only_own_facility(client, two_owners):
    rep = two_owners["rep"]
    ids = [f["facility_id"] for f in client.get(f"{API}/facilities", headers=rep).json()["data"]]
    assert ids == [two_owners["f1"]]
    assert client.get(f"{API}/facilities/{two_owners['f1']}", headers=rep).status_code == 200
    assert client.get(f"{API}/facilities/{two_owners['f2']}", headers=rep).status_code == 404


def test_owner_sees_only_own_dossiers_and_documents(client, two_owners):
    rep = two_owners["rep"]
    dossiers = client.get(f"{API}/dossiers", headers=rep).json()["data"]
    assert [d["dossier_id"] for d in dossiers] == [two_owners["d1"]]
    documents = client.get(f"{API}/documents", headers=rep).json()["data"]
    assert [d["document_id"] for d in documents] == [two_owners["doc1"]]
    assert client.get(f"{API}/dossiers/{two_owners['d2']}", headers=rep).status_code == 404
    assert client.get(f"{API}/documents/{two_owners['doc2']}", headers=rep).status_code == 404
    assert client.get(f"{API}/facility-owners", headers=rep).json()["meta"]["total"] == 1


def test_owner_can_add_documents_to_own_dossier_only(client, two_owners, make_doc_type):
    rep, tid = two_owners["rep"], make_doc_type()
    ok = client.post(f"{API}/documents", headers=rep,
                     json={"dossier_id": two_owners["d1"], "document_type_id": tid, "title": "Của tôi"})
    assert ok.status_code == 201
    other = client.post(f"{API}/documents", headers=rep,
                        json={"dossier_id": two_owners["d2"], "document_type_id": tid, "title": "Của người khác"})
    assert other.status_code == 400
    assert "dossier_id" in other.json()["error"]["details"]
    assert client.patch(f"{API}/documents/{two_owners['doc2']}", headers=rep,
                        json={"title": "Sửa lén"}).status_code == 404


def test_owner_cannot_edit_delete_or_restore(client, two_owners):
    rep, f1, d1 = two_owners["rep"], two_owners["f1"], two_owners["d1"]
    assert client.patch(f"{API}/facilities/{f1}", headers=rep, json={"name": "x"}).status_code == 403
    assert client.delete(f"{API}/facilities/{f1}", headers=rep).status_code == 403
    assert client.delete(f"{API}/dossiers/{d1}", headers=rep).status_code == 403
    assert client.post(f"{API}/dossiers/{d1}/restore", headers=rep).status_code == 403


def test_owner_history_limited_to_own_facility(client, two_owners):
    rep = two_owners["rep"]
    assert client.get(f"{API}/facilities/{two_owners['f1']}/history", headers=rep).status_code == 200
    assert client.get(f"{API}/facilities/{two_owners['f2']}/history", headers=rep).status_code == 404
    logs = client.get(f"{API}/audit-logs", headers=rep).json()["data"]
    assert logs and {x["facility_id"] for x in logs} == {two_owners["f1"]}


def test_owner_loses_access_when_deleted_or_link_expired(client, full, post, make_facility, as_user):
    rep = as_user(7, ["REPRESENTATIVE"], *OWNER_PERMISSIONS)
    f_old, f_live = make_facility(), make_facility()
    post("facility-owners", facility_id=f_old, owner_user_id=7, role="owner", to_date="2020-01-01")
    post("facility-owners", facility_id=f_live, owner_user_id=7, role="owner")
    ids = [f["facility_id"] for f in client.get(f"{API}/facilities", headers=rep).json()["data"]]
    assert ids == [f_live]

    client.delete(f"{API}/facilities/{f_live}", headers=full)
    assert client.get(f"{API}/facilities", headers=rep).json()["data"] == []
    assert client.get(f"{API}/facilities/{f_live}/history", headers=rep).status_code == 404


def test_owner_sees_only_linked_organizations(client, post, make_facility, two_owners):
    org1 = post("organizations", name="Công ty một")["organization_id"]
    org2 = post("organizations", name="Công ty hai")["organization_id"]
    post("facility-owners", facility_id=two_owners["f1"], organization_id=org1, role="manager")
    post("facility-owners", facility_id=two_owners["f2"], organization_id=org2, role="manager")
    ids = [o["organization_id"] for o in client.get(f"{API}/organizations", headers=two_owners["rep"]).json()["data"]]
    assert ids == [org1]


def test_manager_inspector_and_unknown_subject(client, two_owners, as_user):
    both = client.get(f"{API}/facilities", headers=as_user(2, ["MANAGER"], *OWNER_PERMISSIONS))
    assert both.json()["meta"]["total"] == 2
    # nhiều vai trò, trong đó có vai trò không phải chủ cơ sở: không bị giới hạn
    mixed = client.get(f"{API}/facilities", headers=as_user(7, ["REPRESENTATIVE", "INSPECTOR"], *OWNER_PERMISSIONS))
    assert mixed.json()["meta"]["total"] == 2
    # token chủ cơ sở nhưng `sub` không phải số: không khớp cơ sở nào
    nobody = client.get(f"{API}/facilities", headers=as_user("abc", ["REPRESENTATIVE"], *OWNER_PERMISSIONS))
    assert nobody.json()["data"] == []


# ===== Tải file lên / về =====================================================
def test_upload_pdf_then_download(client, full, make_document):
    did = make_document()
    r = upload(client, full, did, change_note="Bản đầu")
    assert r.status_code == 201, r.json()
    data = r.json()["data"]
    assert data["version"] == 1 and data["file_name"] == "giay-phep.pdf"
    assert data["mime_type"] == "application/pdf" and data["file_size"] == len(PDF)
    assert data["uploaded_by"] == 1
    assert data["versions"][0]["change_note"] == "Bản đầu"
    assert "storage_key" not in data["versions"][0]

    got = client.get(f"{API}/documents/{did}/file", headers=full)
    assert got.status_code == 200 and got.content == PDF
    assert got.headers["content-type"] == "application/pdf"
    assert "giay-phep.pdf" in got.headers["content-disposition"]


def test_second_upload_keeps_old_version_downloadable(client, full, make_document):
    did = make_document()
    upload(client, full, did, name="v1.pdf", content=PDF)
    r = upload(client, full, did, name="anh.png", content=PNG)
    assert r.json()["data"]["version"] == 2

    assert client.get(f"{API}/documents/{did}/file", headers=full).content == PNG
    assert client.get(f"{API}/documents/{did}/versions/1/file", headers=full).content == PDF
    assert client.get(f"{API}/documents/{did}/versions/2/file", headers=full).content == PNG
    assert client.get(f"{API}/documents/{did}/versions/3/file", headers=full).status_code == 404


@pytest.mark.parametrize("name,content", [
    ("virus.exe", b"MZ..."),
    ("gia.pdf", b"khong phai pdf"),
    ("gia.png", PDF),
    ("trong.pdf", b""),
])
def test_upload_rejects_bad_files(client, full, make_document, name, content):
    did = make_document()
    r = upload(client, full, did, name=name, content=content)
    assert r.status_code == 400 and r.json()["error"]["code"] == "VALIDATION_ERROR"
    assert client.get(f"{API}/documents/{did}", headers=full).json()["data"]["versions"] == []


def test_upload_rejects_oversized_file(client, full, make_document, monkeypatch):
    monkeypatch.setenv("MAX_UPLOAD_MB", "1")
    did = make_document()
    r = upload(client, full, did, content=b"%PDF-" + b"0" * (1024 * 1024))
    assert r.status_code == 413 and r.json()["error"]["code"] == "FILE_TOO_LARGE"


def test_upload_and_download_need_permissions(client, headers, full, make_document):
    did = make_document()
    assert upload(client, headers("dossier:read"), did).status_code == 403
    assert upload(client, headers("facility:write"), did).status_code == 403
    upload(client, full, did)
    assert client.get(f"{API}/documents/{did}/file", headers=headers("facility:read")).status_code == 403
    assert client.get(f"{API}/documents/{did}/file", headers=headers("dossier:read")).status_code == 200
    assert client.get(f"{API}/documents/{did}/file").status_code == 401


def test_link_only_version_has_no_stored_file(client, full, make_document):
    did = make_document(file_url="http://noi-khac/v1.pdf")
    assert client.get(f"{API}/documents/{did}/file", headers=full).status_code == 404


def test_upload_to_missing_or_deleted_document_is_404(client, full, make_document):
    assert upload(client, full, 999).status_code == 404
    did = make_document()
    upload(client, full, did)
    client.delete(f"{API}/documents/{did}", headers=full)
    assert upload(client, full, did).status_code == 404
    assert client.get(f"{API}/documents/{did}/file", headers=full).status_code == 404
    client.post(f"{API}/documents/{did}/restore", headers=full)
    assert client.get(f"{API}/documents/{did}/file", headers=full).status_code == 200


def test_owner_downloads_only_own_files(client, full, two_owners):
    upload(client, full, two_owners["doc1"])
    upload(client, full, two_owners["doc2"], content=PNG, name="b.png")
    rep = two_owners["rep"]
    assert client.get(f"{API}/documents/{two_owners['doc1']}/file", headers=rep).status_code == 200
    assert client.get(f"{API}/documents/{two_owners['doc2']}/file", headers=rep).status_code == 404
    # chủ cơ sở có quyền ghi hồ sơ nên tải file lên tài liệu của mình được, của người khác thì không
    assert upload(client, rep, two_owners["doc1"], content=PNG, name="moi.png").status_code == 201
    assert upload(client, rep, two_owners["doc2"]).status_code == 404


def test_file_name_and_path_are_safe(tmp_path, monkeypatch):
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "kho"))
    assert file_storage.clean_name("..\\..\\evil.pdf") == "evil.pdf"
    assert file_storage.clean_name("a/b/c.png") == "c.png"
    with pytest.raises(NotFoundError):
        file_storage.path_of("../ngoai-kho.txt")
    key = file_storage.save(5, 1, ".pdf", PDF)
    assert key.startswith("5/v1/") and file_storage.path_of(key).read_bytes() == PDF


# ===== Bảng phân quyền: nhóm facility và nhóm dossier tách nhau ===============
@pytest.mark.parametrize("method,path,perms", [
    ("get", "dossiers", ("facility:read", "facility:write")),
    ("get", "documents", ("facility:read",)),
    ("get", "fire-fighting-plans", ("facility:read",)),
    ("post", "documents", ("facility:write", "dossier:read")),
    ("get", "facilities", ("dossier:read", "dossier:write")),
    ("get", "organizations", ("dossier:read",)),
    ("post", "facilities", ("facility:read", "dossier:write")),
])
def test_permission_groups_are_separate(client, headers, method, path, perms):
    r = getattr(client, method)(f"{API}/{path}", headers=headers(*perms))
    assert r.status_code == 403
