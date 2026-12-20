"""UC06.07-06.09 – Cán bộ và đại diện cơ sở cùng ký; cơ sở từ chối ký (lý do + ảnh);
gửi bản sao cho cơ sở và Manager.   Chạy: pytest -m flow_report -v
"""
import pytest

from .conftest import API

pytestmark = pytest.mark.flow_report

PHOTOS = ["https://files.example.com/tu-choi-1.jpg", "https://files.example.com/tu-choi-2.jpg"]


def err(resp):
    return resp.json()["error"]


def url(rid, action=""):
    return f"{API}/inspection-reports/{rid}{action}"


def detail(client, full, rid):
    return client.get(url(rid), headers=full).json()["data"]


def officer_sign(client, full, rid, **body):
    return client.post(url(rid, "/sign-officer"), headers=full, json=body or None)


def facility_sign(client, full, rid, **body):
    return client.post(url(rid, "/sign-facility"), headers=full, json=body)


def refuse(client, full, rid, **overrides):
    body = {"signer_name": "Nguyễn Văn A", "signer_position": "Giám đốc",
            "refusal_reason": "Không đồng ý với kết luận mục 2", "evidence_urls": PHOTOS}
    body.update(overrides)
    return client.post(url(rid, "/refuse-facility"), headers=full, json=body)


def send(client, full, rid):
    return client.post(url(rid, "/send"), headers=full)


@pytest.fixture()
def draft(client, full, make_completed_official):
    off = make_completed_official()
    r = client.post(f"{API}/official-inspections/{off['iid']}/generate-report", headers=full)
    assert r.status_code == 200, r.json()
    return r.json()["data"]["inspection_report_id"]


@pytest.fixture()
def officer_signed(client, full, draft):
    assert officer_sign(client, full, draft).status_code == 200
    return draft


# ===== UC06.07: cán bộ ký ====================================================
def test_officer_signs(client, full, draft):
    r = officer_sign(client, full, draft, signer_name="Đại úy Trần B",
                     signed_file_url="https://files.example.com/ky-can-bo.pdf")
    assert r.status_code == 200, r.json()
    data = r.json()["data"]
    assert data["status"] == "PARTIALLY_SIGNED"
    assert len(data["signatures"]) == 1
    sig = data["signatures"][0]
    assert (sig["signer_role"], sig["decision"]) == ("OFFICER", "SIGNED")
    assert sig["signer_user_id"] == 1          # từ claim sub của token
    assert sig["signer_name"] == "Đại úy Trần B"
    assert sig["signed_at"] is not None


def test_officer_can_sign_without_a_body(client, full, draft):
    r = client.post(url(draft, "/sign-officer"), headers=full)
    assert r.status_code == 200
    assert r.json()["data"]["status"] == "PARTIALLY_SIGNED"


def test_officer_cannot_sign_an_empty_report(client, full, make_completed_official):
    iid = make_completed_official()["iid"]
    r = client.post(f"{API}/inspection-reports", headers=full, json={
        "official_inspection_id": iid, "report_no": "BB-RONG", "report_date": "2026-12-20"})
    rid = r.json()["data"]["inspection_report_id"]
    r = officer_sign(client, full, rid)
    assert r.status_code == 400 and "content" in err(r)["details"]


def test_officer_cannot_sign_twice(client, full, officer_signed):
    r = officer_sign(client, full, officer_signed)
    assert r.status_code == 409 and err(r)["code"] == "INVALID_TRANSITION"


def test_report_is_locked_once_signed(client, full, officer_signed):
    r = client.put(url(officer_signed), headers=full, json={"content": "sửa"})
    assert r.status_code == 409 and err(r)["code"] == "INSPECTION_LOCKED"
    r = client.delete(url(officer_signed), headers=full)
    assert r.status_code == 409 and err(r)["code"] == "INSPECTION_LOCKED"


# ===== UC06.07: đại diện cơ sở ký ===========================================
def test_facility_cannot_sign_before_the_officer(client, full, draft):
    r = facility_sign(client, full, draft, signer_name="Nguyễn Văn A")
    assert r.status_code == 409 and err(r)["code"] == "INVALID_TRANSITION"


def test_facility_signs_after_the_officer(client, full, officer_signed):
    r = facility_sign(client, full, officer_signed, signer_name="Nguyễn Văn A",
                      signer_position="Giám đốc")
    assert r.status_code == 200, r.json()
    data = r.json()["data"]
    assert data["status"] == "SIGNED"
    assert [s["signer_role"] for s in data["signatures"]] == ["OFFICER", "FACILITY"]
    facility = data["signatures"][1]
    assert facility["decision"] == "SIGNED"
    assert (facility["signer_name"], facility["signer_position"]) == ("Nguyễn Văn A", "Giám đốc")


def test_facility_signature_needs_a_name(client, full, officer_signed):
    r = client.post(url(officer_signed, "/sign-facility"), headers=full, json={})
    assert r.status_code == 400 and "signer_name" in err(r)["details"]
    r = facility_sign(client, full, officer_signed, signer_name="   ")
    assert r.status_code == 400 and "signer_name" in err(r)["details"]
    assert detail(client, full, officer_signed)["status"] == "PARTIALLY_SIGNED"


def test_facility_cannot_sign_twice(client, full, officer_signed):
    facility_sign(client, full, officer_signed, signer_name="A")
    r = facility_sign(client, full, officer_signed, signer_name="A")
    assert r.status_code == 409 and err(r)["code"] == "INVALID_TRANSITION"


# ===== UC06.08: cơ sở từ chối ký ============================================
def test_facility_refuses_with_reason_and_photos(client, full, notifier, officer_signed):
    r = refuse(client, full, officer_signed)
    assert r.status_code == 200, r.json()
    data = r.json()["data"]
    assert data["status"] == "REFUSED"
    sig = data["signatures"][1]
    assert (sig["signer_role"], sig["decision"]) == ("FACILITY", "REFUSED")
    assert sig["refusal_reason"] == "Không đồng ý với kết luận mục 2"
    assert sig["evidence_urls"] == PHOTOS
    assert sig["signer_name"] == "Nguyễn Văn A"

    call = notifier.calls[-1]
    assert call["event"] == "REPORT_REFUSED" and call["roles"] == ["MANAGER"]
    assert call["payload"]["facility_id"] == 1
    assert call["payload"]["refusal_reason"] == "Không đồng ý với kết luận mục 2"


@pytest.mark.parametrize("override, field", [
    ({"refusal_reason": ""}, "refusal_reason"),
    ({"refusal_reason": "   "}, "refusal_reason"),
    ({"evidence_urls": []}, "evidence_urls"),
    ({"evidence_urls": ["  "]}, "evidence_urls"),
    ({"signer_name": " "}, "signer_name"),
])
def test_refusal_needs_reason_photos_and_name(client, full, officer_signed, override, field):
    r = refuse(client, full, officer_signed, **override)
    assert r.status_code == 400
    assert field in err(r)["details"]
    assert detail(client, full, officer_signed)["status"] == "PARTIALLY_SIGNED"


def test_refusal_without_photos_field_is_rejected(client, full, officer_signed):
    r = client.post(url(officer_signed, "/refuse-facility"), headers=full,
                    json={"signer_name": "A", "refusal_reason": "Không đồng ý"})
    assert r.status_code == 400 and "evidence_urls" in err(r)["details"]


def test_refusal_needs_the_officer_to_sign_first(client, full, draft):
    r = refuse(client, full, draft)
    assert r.status_code == 409 and err(r)["code"] == "INVALID_TRANSITION"


def test_no_signing_or_second_refusal_after_refusal(client, full, officer_signed):
    refuse(client, full, officer_signed)
    for r in (facility_sign(client, full, officer_signed, signer_name="A"),
              refuse(client, full, officer_signed)):
        assert r.status_code == 409 and err(r)["code"] == "INVALID_TRANSITION"


# ===== UC06.09: gửi bản sao cho cơ sở và Manager ============================
def test_send_signed_report(client, full, notifier, officer_signed):
    facility_sign(client, full, officer_signed, signer_name="A")
    r = send(client, full, officer_signed)
    assert r.status_code == 200, r.json()
    data = r.json()["data"]
    assert data["status"] == "SENT"
    assert data["sent_at"] is not None and data["sent_by"] == 1

    call = notifier.calls[-1]
    assert call["event"] == "REPORT_SENT"
    assert set(call["roles"]) == {"FACILITY_OWNER", "MANAGER"}
    assert call["payload"]["facility_id"] == 1
    assert call["payload"]["facility_refused_to_sign"] is False


def test_send_report_the_facility_refused_to_sign(client, full, notifier, officer_signed):
    refuse(client, full, officer_signed)
    r = send(client, full, officer_signed)
    assert r.status_code == 200 and r.json()["data"]["status"] == "SENT"
    call = notifier.calls[-1]
    assert set(call["roles"]) == {"FACILITY_OWNER", "MANAGER"}
    assert call["payload"]["facility_refused_to_sign"] is True


def test_cannot_send_before_the_facility_responds(client, full, draft):
    r = send(client, full, draft)
    assert r.status_code == 409 and err(r)["code"] == "INVALID_TRANSITION"
    officer_sign(client, full, draft)
    r = send(client, full, draft)
    assert r.status_code == 409 and err(r)["code"] == "INVALID_TRANSITION"


def test_cannot_send_twice(client, full, notifier, officer_signed):
    facility_sign(client, full, officer_signed, signer_name="A")
    send(client, full, officer_signed)
    before = len(notifier.calls)
    r = send(client, full, officer_signed)
    assert r.status_code == 409 and err(r)["code"] == "INVALID_TRANSITION"
    assert len(notifier.calls) == before


def test_notification_failure_does_not_undo_send(client, full, notifier, officer_signed):
    facility_sign(client, full, officer_signed, signer_name="A")
    notifier.fail = True
    assert send(client, full, officer_signed).status_code == 200
    assert detail(client, full, officer_signed)["status"] == "SENT"


# ===== Quyền ================================================================
def test_signing_and_sending_need_write_permission(client, headers, officer_signed):
    read_only = headers("inspection:read")
    for r in (
        client.post(url(officer_signed, "/sign-officer"), headers=read_only),
        client.post(url(officer_signed, "/sign-facility"), headers=read_only, json={"signer_name": "A"}),
        client.post(url(officer_signed, "/refuse-facility"), headers=read_only,
                    json={"signer_name": "A", "refusal_reason": "x", "evidence_urls": PHOTOS}),
        client.post(url(officer_signed, "/send"), headers=read_only),
    ):
        assert r.status_code == 403


# ===== Toàn bộ luồng ========================================================
def test_full_report_flow(client, full, notifier, make_submitted_self, make_completed_official):
    make_submitted_self(results=("PASS", "PASS", "PASS"))
    off = make_completed_official(results=("PASS", "FAIL", "PASS"))
    iid = off["iid"]

    comparison = client.get(f"{API}/official-inspections/{iid}/comparison", headers=full).json()["data"]
    assert comparison["summary"]["self_pass_official_fail"] == 1

    rid = client.post(f"{API}/official-inspections/{iid}/generate-report",
                      headers=full).json()["data"]["inspection_report_id"]
    assert officer_sign(client, full, rid, signer_name="Đại úy Trần B").status_code == 200
    assert facility_sign(client, full, rid, signer_name="Nguyễn Văn A").status_code == 200
    assert send(client, full, rid).status_code == 200

    data = detail(client, full, rid)
    assert data["status"] == "SENT"
    assert [s["signer_role"] for s in data["signatures"]] == ["OFFICER", "FACILITY"]
    assert [c["event"] for c in notifier.calls] == [
        "SELF_INSPECTION_SUBMITTED", "INSPECTION_COMPLETED", "REPORT_SENT"]
