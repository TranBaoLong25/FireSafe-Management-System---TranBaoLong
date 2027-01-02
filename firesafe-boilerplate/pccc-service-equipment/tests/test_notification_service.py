"""Notification Service (UC10.09): API gửi email, nhật ký trạng thái, gửi lại khi lỗi,
tích hợp với tác vụ cảnh báo. Chạy: pytest -m notify -v"""
import threading
from datetime import date, timedelta

import pytest

from app.jobs import alerts as job
from app.jobs import notification_retry as retry_job
from app.models import NotificationLog
from app.notify import mailer as mailer_module
from app.notify.mailer import MailError
from app.services import notification_service as svc
from app.services.notification_service import NotificationService

from .conftest import API

pytestmark = pytest.mark.notify

URL = f"{API}/notifications"
TODAY = date(2026, 12, 11)


def d(offset):
    return (date.today() + timedelta(days=offset)).isoformat()


class FakeMailer:
    """Bộ gửi thư giả. Mỗi phần tử của `outcomes` là None (gửi được) hoặc lỗi cần ném ra;
    hết danh sách thì lần nào cũng gửi được."""

    def __init__(self, *outcomes):
        self.outcomes = list(outcomes)
        self.sent = []

    def send(self, to, subject, body):
        outcome = self.outcomes.pop(0) if self.outcomes else None
        if outcome is not None:
            raise outcome
        self.sent.append((to, subject, body))


@pytest.fixture()
def use_mailer(monkeypatch):
    """Cắm bộ gửi thư giả (hoặc None = chưa cấu hình SMTP) thay cho cấu hình thật."""
    def _use(mailer):
        monkeypatch.setattr(mailer_module, "get_mailer", lambda: mailer)
        return mailer
    return _use


@pytest.fixture()
def send(client, full):
    def _send(**extra):
        body = {"to": ["a@x.vn"], "subject": "Tiêu đề", "body": "Nội dung", **extra}
        return client.post(f"{URL}/email", headers=full, json=body)
    return _send


@pytest.fixture()
def db(app):
    session = app.state.session_factory()
    yield session
    session.close()


def first(response):
    assert response.status_code == 201, response.json()
    return response.json()["data"][0]


# ======================================================================= gửi thư
def test_gui_thanh_cong_ghi_trang_thai_sent(send, use_mailer):
    mailer = use_mailer(FakeMailer())
    row = first(send(purpose="INSPECTION_MINUTES", source="pccc-service-inspection",
                     reference="BB-001"))
    assert row["status"] == "SENT" and row["attempts"] == 1 and row["max_attempts"] == 3
    assert row["sent_at"] is not None and row["last_error"] is None
    assert row["next_attempt_at"] is None and row["channel"] == "EMAIL"
    assert row["purpose"] == "INSPECTION_MINUTES" and row["reference"] == "BB-001"
    assert "body" not in row  # nội dung thư không trả lại qua API
    assert mailer.sent == [("a@x.vn", "Tiêu đề", "Nội dung")]


def test_nhieu_nguoi_nhan_moi_nguoi_mot_dong_va_bo_dia_chi_trung(client, full, use_mailer):
    mailer = use_mailer(FakeMailer())
    r = client.post(f"{URL}/email", headers=full, json={
        "to": ["a@x.vn", "A@X.VN", "b@x.vn"], "subject": "s", "body": "b"})
    assert r.status_code == 201
    rows = r.json()["data"]
    assert [x["recipient"] for x in rows] == ["a@x.vn", "b@x.vn"]
    assert len({x["notification_id"] for x in rows}) == 2
    assert [m[0] for m in mailer.sent] == ["a@x.vn", "b@x.vn"]


def test_loi_tam_thi_de_pending_va_hen_gui_lai(send, use_mailer):
    use_mailer(FakeMailer(MailError("Không gửi được qua SMTP: mạng đứt")))
    row = first(send())
    assert row["status"] == "PENDING" and row["attempts"] == 1
    assert "mạng đứt" in row["last_error"]
    assert row["next_attempt_at"] is not None and row["sent_at"] is None


def test_loi_vinh_vien_thi_failed_ngay(send, use_mailer):
    use_mailer(FakeMailer(MailError("Địa chỉ nhận bị từ chối", permanent=True)))
    row = first(send())
    assert row["status"] == "FAILED" and row["attempts"] == 1
    assert row["next_attempt_at"] is None and "từ chối" in row["last_error"]


def test_loi_la_khong_phai_mailerror_van_duoc_ghi_lai(send, use_mailer):
    use_mailer(FakeMailer(RuntimeError("boom")))
    row = first(send())
    assert row["status"] == "PENDING" and row["last_error"].startswith("Lỗi không mong đợi")


def test_chua_cau_hinh_smtp_thi_failed_khong_ton_luot_thu(send, use_mailer):
    use_mailer(None)
    row = first(send())
    assert row["status"] == "FAILED" and row["attempts"] == 0
    assert "SMTP_HOST" in row["last_error"]


def test_mot_nguoi_loi_khong_lam_hong_nhung_nguoi_khac(client, full, use_mailer):
    use_mailer(FakeMailer(None, MailError("lỗi tạm"), None))
    r = client.post(f"{URL}/email", headers=full, json={
        "to": ["a@x.vn", "b@x.vn", "c@x.vn"], "subject": "s", "body": "b"})
    assert [x["status"] for x in r.json()["data"]] == ["SENT", "PENDING", "SENT"]


# ================================================================ gửi lại khi lỗi
def test_toi_gio_hen_thi_gui_lai_duoc(app, db, send, use_mailer, client, full):
    use_mailer(FakeMailer(MailError("mạng đứt")))
    row = first(send())
    start = svc.utcnow()

    too_early = NotificationService.retry_due(db, now=start)
    assert too_early == {"processed": 0, "sent": 0, "pending": 0, "failed": 0}

    due = NotificationService.retry_due(db, now=start + timedelta(minutes=10))
    assert due == {"processed": 1, "sent": 1, "pending": 0, "failed": 0}
    detail = client.get(f"{URL}/{row['notification_id']}", headers=full).json()["data"]
    assert detail["status"] == "SENT" and detail["attempts"] == 2 and detail["last_error"] is None


def test_het_so_lan_thu_thi_failed_va_khong_thu_nua(db, send, use_mailer, monkeypatch):
    monkeypatch.setenv("NOTIFY_MAX_ATTEMPTS", "2")
    mailer = use_mailer(FakeMailer(MailError("lần 1"), MailError("lần 2")))
    row = first(send())
    assert row["status"] == "PENDING" and row["max_attempts"] == 2

    later = svc.utcnow() + timedelta(hours=1)
    assert NotificationService.retry_due(db, now=later)["failed"] == 1
    entry = db.get(NotificationLog, row["notification_id"])
    assert (entry.status, entry.attempts, entry.next_attempt_at) == ("FAILED", 2, None)
    assert "lần 2" in entry.last_error

    assert NotificationService.retry_due(db, now=later + timedelta(days=1))["processed"] == 0
    assert mailer.sent == []


def test_thoi_gian_cho_theo_bien_moi_truong_va_tang_gap_doi(db, use_mailer, monkeypatch):
    monkeypatch.setenv("NOTIFY_RETRY_BASE_MINUTES", "10")
    use_mailer(FakeMailer(MailError("a"), MailError("b")))
    now = svc.utcnow()
    (row,) = NotificationService.send_email(db, to=["a@x.vn"], subject="s", body="b", now=now)
    assert row["next_attempt_at"] == now + timedelta(minutes=10)
    again = now + timedelta(minutes=11)
    NotificationService.retry_due(db, now=again)
    entry = db.get(NotificationLog, row["notification_id"])
    assert entry.attempts == 2 and entry.next_attempt_at == again + timedelta(minutes=20)


def test_quet_gui_lai_chi_lay_thu_pending_da_toi_gio(db, use_mailer):
    now = svc.utcnow()
    use_mailer(FakeMailer(MailError("x"), MailError("y"), None))
    NotificationService.send_email(db, to=["a@x.vn"], subject="s", body="b", now=now)
    NotificationService.send_email(db, to=["b@x.vn"], subject="s", body="b",
                                   now=now + timedelta(hours=5))
    NotificationService.send_email(db, to=["c@x.vn"], subject="s", body="b", now=now)  # đã gửi
    result = NotificationService.retry_due(db, now=now + timedelta(minutes=30))
    assert result["processed"] == 1  # chỉ thư của a@x.vn đã tới giờ


def test_quet_gui_lai_khong_lam_gi_khi_chua_cau_hinh_smtp(db, use_mailer):
    use_mailer(FakeMailer(MailError("x")))
    NotificationService.send_email(db, to=["a@x.vn"], subject="s", body="b")
    use_mailer(None)
    assert NotificationService.retry_due(db, now=svc.utcnow() + timedelta(days=1))["processed"] == 0


def test_api_quet_gui_lai(client, full, use_mailer):
    use_mailer(FakeMailer())
    r = client.post(f"{URL}/retry-due", headers=full)
    assert r.status_code == 200
    assert r.json()["data"] == {"processed": 0, "sent": 0, "pending": 0, "failed": 0}


def test_gui_lai_tay_thu_failed(client, full, send, use_mailer):
    use_mailer(None)
    row = first(send())
    mailer = use_mailer(FakeMailer())
    r = client.post(f"{URL}/{row['notification_id']}/retry", headers=full)
    assert r.status_code == 200, r.json()
    assert r.json()["data"]["status"] == "SENT" and r.json()["data"]["attempts"] == 1
    assert mailer.sent == [("a@x.vn", "Tiêu đề", "Nội dung")]


def test_gui_lai_tay_tinh_lai_so_lan_thu(client, full, send, use_mailer):
    use_mailer(FakeMailer(MailError("vĩnh viễn", permanent=True)))
    row = first(send())
    use_mailer(FakeMailer(MailError("vẫn lỗi tạm")))
    r = client.post(f"{URL}/{row['notification_id']}/retry", headers=full).json()["data"]
    assert r["status"] == "PENDING" and r["attempts"] == 1


def test_khong_gui_lai_thu_da_gui_roi(client, full, send, use_mailer):
    use_mailer(FakeMailer())
    row = first(send())
    r = client.post(f"{URL}/{row['notification_id']}/retry", headers=full)
    assert r.status_code == 409 and r.json()["error"]["code"] == "CONFLICT"


def test_gui_lai_tay_khi_chua_cau_hinh_smtp_tra_409(client, full, send, use_mailer):
    use_mailer(None)
    row = first(send())
    r = client.post(f"{URL}/{row['notification_id']}/retry", headers=full)
    assert r.status_code == 409 and "SMTP_HOST" in r.json()["error"]["message"]


def test_gui_lai_thu_khong_ton_tai_tra_404(client, full, use_mailer):
    use_mailer(FakeMailer())
    assert client.post(f"{URL}/9999/retry", headers=full).status_code == 404


# ====================================================================== quên mật khẩu
def test_thu_quen_mat_khau_xoa_noi_dung_sau_khi_gui(db, send, use_mailer):
    use_mailer(FakeMailer())
    row = first(send(purpose="PASSWORD_RESET", body="https://pccc/dat-lai?token=bi-mat"))
    assert row["status"] == "SENT"
    assert db.get(NotificationLog, row["notification_id"]).body is None


def test_thu_khac_giu_noi_dung_de_gui_lai(db, send, use_mailer):
    use_mailer(FakeMailer())
    row = first(send(purpose="ALERT", body="nội dung cảnh báo"))
    assert db.get(NotificationLog, row["notification_id"]).body == "nội dung cảnh báo"


def test_thu_quen_mat_khau_loi_het_han_cung_bi_xoa_noi_dung_va_khong_gui_lai_duoc(
        client, full, db, send, use_mailer):
    use_mailer(FakeMailer(MailError("sai địa chỉ", permanent=True)))
    row = first(send(purpose="PASSWORD_RESET", body="liên kết bí mật"))
    assert row["status"] == "FAILED"
    assert db.get(NotificationLog, row["notification_id"]).body is None
    use_mailer(FakeMailer())
    r = client.post(f"{URL}/{row['notification_id']}/retry", headers=full)
    assert r.status_code == 409 and "Nội dung" in r.json()["error"]["message"]


# ============================================================================ nhật ký
def test_xem_danh_sach_loc_va_chi_tiet(client, full, send, use_mailer):
    use_mailer(FakeMailer(None, MailError("x", permanent=True), None))
    first(send(to=["an@x.vn"], subject="Lịch kiểm tra tháng 12", purpose="INSPECTION_SCHEDULE"))
    bad = first(send(to=["binh@x.vn"], subject="Biên bản số 7", purpose="INSPECTION_MINUTES"))
    first(send(to=["cuong@x.vn"], subject="Cảnh báo", purpose="ALERT", source="equipment"))

    r = client.get(URL, headers=full)
    assert r.status_code == 200
    assert r.json()["meta"] == {"page": 1, "limit": 20, "total": 3, "total_pages": 1}
    assert [x["recipient"] for x in r.json()["data"]] == ["cuong@x.vn", "binh@x.vn", "an@x.vn"]
    assert all("body" not in x for x in r.json()["data"])

    def ids(**params):
        return [x["recipient"] for x in client.get(URL, headers=full, params=params).json()["data"]]

    assert ids(status="FAILED") == ["binh@x.vn"]
    assert ids(purpose="ALERT") == ["cuong@x.vn"]
    assert ids(source="equipment") == ["cuong@x.vn"]
    assert ids(recipient="an@x.vn") == ["an@x.vn"]
    assert ids(q="Biên bản") == ["binh@x.vn"]

    detail = client.get(f"{URL}/{bad['notification_id']}", headers=full)
    assert detail.status_code == 200 and detail.json()["data"]["status"] == "FAILED"
    assert "body" not in detail.json()["data"]
    assert client.get(f"{URL}/9999", headers=full).status_code == 404


def test_loc_theo_trang_thai_khong_hop_le_tra_400(client, full):
    assert client.get(URL, headers=full, params={"status": "KHAC"}).status_code == 400


# ===================================================================== kiểm tra dữ liệu
@pytest.mark.parametrize("change,field", [
    ({"to": []}, "to"),
    ({"to": ["khong-hop-le"]}, "to"),
    ({"to": ["a@x.vn"] * 21}, "to"),
    ({"subject": ""}, "subject"),
    ({"subject": "   "}, "subject"),
    ({"subject": "dòng 1\nBcc: ke-xau@x.vn"}, "subject"),
    ({"subject": "x" * 256}, "subject"),
    ({"body": ""}, "body"),
    ({"purpose": "SPAM"}, "purpose"),
    ({"cc": ["b@x.vn"]}, "cc"),
])
def test_du_lieu_gui_thu_khong_hop_le_tra_400(client, full, change, field):
    body = {"to": ["a@x.vn"], "subject": "s", "body": "b", **change}
    r = client.post(f"{URL}/email", headers=full, json=body)
    assert r.status_code == 400, r.json()
    assert r.json()["error"]["code"] == "VALIDATION_ERROR"
    assert field in r.json()["error"]["details"]


def test_thieu_truong_bat_buoc_tra_400(client, full):
    r = client.post(f"{URL}/email", headers=full, json={"to": ["a@x.vn"]})
    assert r.status_code == 400
    assert set(r.json()["error"]["details"]) == {"subject", "body"}


# ============================================================================== phân quyền
def test_phan_quyen_gui_va_xem_nhat_ky(client, headers):
    body = {"to": ["a@x.vn"], "subject": "s", "body": "b"}
    assert client.post(f"{URL}/email", json=body).status_code == 401
    assert client.get(URL).status_code == 401
    read_only = headers("notification:read")
    assert client.post(f"{URL}/email", headers=read_only, json=body).status_code == 403
    assert client.post(f"{URL}/retry-due", headers=read_only).status_code == 403
    assert client.post(f"{URL}/1/retry", headers=read_only).status_code == 403
    assert client.get(URL, headers=read_only).status_code == 200
    assert client.get(URL, headers=headers("notification:send")).status_code == 403
    assert client.get(f"{URL}/1", headers=headers("notification:send")).status_code == 403
    assert client.get(URL, headers=headers("equipment:read")).status_code == 403


# ======================================================================= biến môi trường
def test_so_lan_thu_toi_da_doc_tu_moi_truong(monkeypatch):
    monkeypatch.delenv("NOTIFY_MAX_ATTEMPTS", raising=False)
    assert svc.max_attempts() == 3
    monkeypatch.setenv("NOTIFY_MAX_ATTEMPTS", "5")
    assert svc.max_attempts() == 5
    for bad in ("0", "11", "abc", "-1", ""):
        monkeypatch.setenv("NOTIFY_MAX_ATTEMPTS", bad)
        assert svc.max_attempts() == 3


def test_thoi_gian_cho_co_so_doc_tu_moi_truong(monkeypatch):
    monkeypatch.delenv("NOTIFY_RETRY_BASE_MINUTES", raising=False)
    assert svc.retry_base_minutes() == 5
    monkeypatch.setenv("NOTIFY_RETRY_BASE_MINUTES", "15")
    assert svc.retry_base_minutes() == 15
    monkeypatch.setenv("NOTIFY_RETRY_BASE_MINUTES", "0")
    assert svc.retry_base_minutes() == 5


# ============================================================================ luồng nền
def test_luong_gui_lai_chay_dinh_ky_va_khong_chet_khi_loi(monkeypatch):
    done, calls = threading.Event(), []

    def flaky(session_factory):
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("lỗi giả")
        if len(calls) >= 3:
            done.set()
        return {}

    monkeypatch.setattr(retry_job, "run_retry_once", flaky)
    worker = retry_job.RetryWorker(object(), 0.01)
    worker.start()
    assert done.wait(5), "luồng nền đã chết sau lỗi đầu tiên"
    worker.stop()
    assert not worker._thread.is_alive()


def test_run_retry_once_mo_va_dong_phien_lam_viec(app, use_mailer):
    use_mailer(FakeMailer())
    assert retry_job.run_retry_once(app.state.session_factory) == {
        "processed": 0, "sent": 0, "pending": 0, "failed": 0}


def test_bat_tat_luong_gui_lai_theo_bien_moi_truong(monkeypatch):
    started = []
    monkeypatch.setattr(retry_job.RetryWorker, "start", lambda self: started.append(self.interval))
    monkeypatch.setenv("NOTIFY_RETRY_ENABLED", "false")
    assert retry_job.start_retry_worker(object()) is None and started == []

    monkeypatch.delenv("NOTIFY_RETRY_ENABLED")
    monkeypatch.delenv("NOTIFY_RETRY_INTERVAL_SECONDS", raising=False)
    assert retry_job.start_retry_worker(object()) is not None
    monkeypatch.setenv("NOTIFY_RETRY_INTERVAL_SECONDS", "30")
    retry_job.start_retry_worker(object())
    for bad in ("khong-phai-so", "0", "-3"):
        monkeypatch.setenv("NOTIFY_RETRY_INTERVAL_SECONDS", bad)
        retry_job.start_retry_worker(object())
    assert started == [60.0, 30.0, 60.0, 60.0, 60.0]


# ============================================================ nối với tác vụ cảnh báo
@pytest.fixture()
def overdue(make_equipment):
    make_equipment(code="QUA-HAN", next_maintenance_date="2026-12-08")


def run_job(app, **kw):
    kw.setdefault("today", TODAY)
    kw.setdefault("maintenance_days", 30)
    kw.setdefault("certificate_days", 60)
    kw.setdefault("notification_url", "")
    return job.run_once(app.state.session_factory, **kw)


def test_canh_bao_duoc_gui_email_tong_hop_toi_moi_nguoi_nhan(app, overdue, use_mailer, monkeypatch):
    mailer = use_mailer(FakeMailer())
    monkeypatch.setenv("ALERT_EMAIL_TO", "an@x.vn; binh@x.vn ,")
    result = run_job(app)
    assert result["email"] == "SENT" and result["total"] == 1
    assert [m[0] for m in mailer.sent] == ["an@x.vn", "binh@x.vn"]
    _, subject, body = mailer.sent[0]
    assert subject == "[PCCC] 1 cảnh báo thiết bị ngày 11/12/2026"
    assert "QUA-HAN" in body


def test_email_canh_bao_ghi_nhat_ky_dung_muc_dich(app, db, overdue, use_mailer, monkeypatch):
    use_mailer(FakeMailer())
    monkeypatch.setenv("ALERT_EMAIL_TO", "an@x.vn")
    run_job(app)
    (entry,) = db.query(NotificationLog).all()
    assert (entry.purpose, entry.source, entry.reference) == (
        "ALERT", job.SOURCE, "alerts-2026-12-11")


def test_chay_thu_khong_gui_email(app, overdue, use_mailer, monkeypatch):
    mailer = use_mailer(FakeMailer())
    monkeypatch.setenv("ALERT_EMAIL_TO", "an@x.vn")
    assert run_job(app, dry_run=True)["email"] is None and mailer.sent == []


def test_khong_dat_nguoi_nhan_thi_khong_gui_email(app, overdue, use_mailer):
    mailer = use_mailer(FakeMailer())
    assert run_job(app)["email"] is None and mailer.sent == []


def test_khong_co_canh_bao_thi_khong_gui_email(app, use_mailer, monkeypatch):
    mailer = use_mailer(FakeMailer())
    monkeypatch.setenv("ALERT_EMAIL_TO", "an@x.vn")
    assert run_job(app)["email"] is None and mailer.sent == []


def test_email_loi_tam_bao_pending_va_van_tra_ket_qua(app, overdue, use_mailer, monkeypatch):
    use_mailer(FakeMailer(MailError("mạng đứt")))
    monkeypatch.setenv("ALERT_EMAIL_TO", "an@x.vn")
    result = run_job(app)
    assert result["email"] == "PENDING" and result["total"] == 1


def test_chua_cau_hinh_smtp_thi_email_canh_bao_bao_failed(app, overdue, use_mailer, monkeypatch):
    use_mailer(None)
    monkeypatch.setenv("ALERT_EMAIL_TO", "an@x.vn")
    assert run_job(app)["email"] == "FAILED"


def test_loi_khi_ghi_nhan_email_khong_lam_hong_tac_vu(app, overdue, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("CSDL hỏng")
    monkeypatch.setattr(job.NotificationService, "send_email", boom)
    monkeypatch.setenv("ALERT_EMAIL_TO", "an@x.vn")
    result = run_job(app)
    assert result["email"] == "FAILED" and result["total"] == 1


def test_email_di_cung_kenh_notification_url(app, overdue, use_mailer, monkeypatch):
    mailer = use_mailer(FakeMailer())
    monkeypatch.setattr(job, "deliver", lambda *a, **k: True)
    monkeypatch.setenv("ALERT_EMAIL_TO", "an@x.vn")
    result = run_job(app, notification_url="http://noi-bo/alerts")
    assert result["delivery"] == "SENT" and result["email"] == "SENT" and len(mailer.sent) == 1


def test_doc_danh_sach_nguoi_nhan(monkeypatch):
    monkeypatch.delenv("ALERT_EMAIL_TO", raising=False)
    assert job.email_recipients() == []
    monkeypatch.setenv("ALERT_EMAIL_TO", " a@x.vn,b@x.vn ; c@x.vn,, ")
    assert job.email_recipients() == ["a@x.vn", "b@x.vn", "c@x.vn"]


def test_api_chay_tay_tra_ve_trang_thai_email(client, full, make_equipment, use_mailer, monkeypatch):
    use_mailer(FakeMailer())
    monkeypatch.setenv("ALERT_EMAIL_TO", "an@x.vn")
    make_equipment(code="QUA-HAN", next_maintenance_date=d(-3))
    dry = client.post(f"{API}/jobs/alerts/run", headers=full).json()["data"]
    assert dry["email"] is None
    real = client.post(f"{API}/jobs/alerts/run", headers=full, params={"dry_run": "false"})
    assert real.status_code == 200, real.json()
    assert real.json()["data"]["email"] == "SENT"
