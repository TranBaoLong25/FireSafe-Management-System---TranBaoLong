"""Gửi email qua SMTP và quy tắc thuần của Notification Service (UC10.09).
Không cần CSDL hay API. Chạy: pytest -m notify -v"""
import smtplib
from datetime import date, datetime, timedelta

import pytest

from app.notify import mailer, rules
from app.notify.mailer import MailError, SmtpMailer, SmtpSettings

pytestmark = pytest.mark.notify

SMTP_ENV = ("SMTP_HOST", "SMTP_PORT", "SMTP_USERNAME", "SMTP_PASSWORD", "SMTP_FROM",
            "SMTP_STARTTLS", "SMTP_USE_SSL", "SMTP_TIMEOUT")


@pytest.fixture()
def clean_env(monkeypatch):
    for name in SMTP_ENV:
        monkeypatch.delenv(name, raising=False)
    return monkeypatch


# ============================================================ cấu hình SMTP
def test_chua_dat_smtp_host_thi_khong_co_cau_hinh(clean_env):
    assert mailer.smtp_settings() is None
    assert mailer.get_mailer() is None
    clean_env.setenv("SMTP_HOST", "   ")
    assert mailer.smtp_settings() is None


def test_gia_tri_mac_dinh_cua_cau_hinh(clean_env):
    clean_env.setenv("SMTP_HOST", "smtp.noi-bo")
    s = mailer.smtp_settings()
    assert (s.host, s.port, s.use_ssl, s.use_starttls) == ("smtp.noi-bo", 587, False, True)
    assert s.username == "" and s.password == ""
    assert s.sender == mailer.DEFAULT_SENDER and s.timeout == mailer.DEFAULT_TIMEOUT
    assert isinstance(mailer.get_mailer(), SmtpMailer)


def test_doc_cau_hinh_day_du_tu_moi_truong(clean_env):
    for name, value in {"SMTP_HOST": "smtp.gmail.com", "SMTP_PORT": "2525",
                        "SMTP_USERNAME": " pccc@gmail.com ", "SMTP_PASSWORD": "mat khau",
                        "SMTP_FROM": "PCCC <pccc@gmail.com>", "SMTP_STARTTLS": "false",
                        "SMTP_TIMEOUT": "5"}.items():
        clean_env.setenv(name, value)
    s = mailer.smtp_settings()
    assert s.port == 2525 and s.username == "pccc@gmail.com" and s.password == "mat khau"
    assert s.sender == "PCCC <pccc@gmail.com>" and s.use_starttls is False and s.timeout == 5.0


def test_nguoi_gui_mac_dinh_la_tai_khoan_dang_nhap(clean_env):
    clean_env.setenv("SMTP_HOST", "h")
    clean_env.setenv("SMTP_USERNAME", "tai-khoan@x.vn")
    assert mailer.smtp_settings().sender == "tai-khoan@x.vn"


def test_ssl_dung_cong_465_va_tat_starttls(clean_env):
    clean_env.setenv("SMTP_HOST", "h")
    clean_env.setenv("SMTP_USE_SSL", "true")
    s = mailer.smtp_settings()
    assert s.use_ssl is True and s.port == 465 and s.use_starttls is False


@pytest.mark.parametrize("name,bad", [("SMTP_PORT", "abc"), ("SMTP_PORT", "0"),
                                      ("SMTP_PORT", "-5"), ("SMTP_TIMEOUT", "xyz")])
def test_gia_tri_khong_hop_le_thi_dung_mac_dinh(clean_env, name, bad):
    clean_env.setenv("SMTP_HOST", "h")
    clean_env.setenv(name, bad)
    s = mailer.smtp_settings()
    assert s.port == 587 and s.timeout == mailer.DEFAULT_TIMEOUT


# ============================================================ SMTP giả
def make_fake_smtp(fail_at=None, error=None):
    """Lớp SMTP giả. Ghi lại mọi lời gọi; ném `error` khi tới bước `fail_at`."""
    class FakeSMTP:
        instances = []

        def __init__(self, host, port, timeout=None, context=None):
            self.host, self.port, self.timeout, self.context = host, port, timeout, context
            self.calls, self.messages = [], []
            FakeSMTP.instances.append(self)
            self._step("connect")

        def _step(self, name):
            self.calls.append(name)
            if fail_at == name:
                raise error

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            self.calls.append("quit")
            return False

        def starttls(self, context=None):
            self._step("starttls")

        def login(self, user, password):
            self.calls.append(("login", user, password))
            if fail_at == "login":
                raise error

        def send_message(self, message):
            self.messages.append(message)
            self._step("send")
    return FakeSMTP


def settings(**kw):
    base = dict(host="smtp.noi-bo", port=587, username="", password="", sender="pccc@x.vn",
                use_ssl=False, use_starttls=False, timeout=7.0)
    return SmtpSettings(**{**base, **kw})


def test_gui_thanh_cong_co_starttls_va_dang_nhap():
    fake = make_fake_smtp()
    SmtpMailer(settings(use_starttls=True, username="u", password="p"), smtp_class=fake).send(
        "nguoi-nhan@x.vn", "Tiêu đề tiếng Việt", "Nội dung có dấu")
    (conn,) = fake.instances
    assert conn.calls == ["connect", "starttls", ("login", "u", "p"), "send", "quit"]
    assert (conn.host, conn.port, conn.timeout) == ("smtp.noi-bo", 587, 7.0)
    msg = conn.messages[0]
    assert msg["From"] == "pccc@x.vn" and msg["To"] == "nguoi-nhan@x.vn"
    assert msg["Subject"] == "Tiêu đề tiếng Việt"
    assert "Nội dung có dấu" in msg.get_content()


def test_may_chu_khong_can_dang_nhap_thi_bo_qua_login_va_starttls():
    fake = make_fake_smtp()
    SmtpMailer(settings(), smtp_class=fake).send("a@x.vn", "s", "b")
    assert fake.instances[0].calls == ["connect", "send", "quit"]


def test_ket_noi_ssl_dung_lop_smtp_ssl():
    plain, secured = make_fake_smtp(), make_fake_smtp()
    SmtpMailer(settings(use_ssl=True, port=465), smtp_class=plain, ssl_class=secured).send(
        "a@x.vn", "s", "b")
    assert plain.instances == [] and len(secured.instances) == 1
    assert secured.instances[0].port == 465 and secured.instances[0].context is not None


@pytest.mark.parametrize("error,permanent", [
    (smtplib.SMTPRecipientsRefused({"a@x.vn": (550, b"no such user")}), True),
    (smtplib.SMTPRecipientsRefused({"a@x.vn": (450, b"mailbox busy")}), False),
    (smtplib.SMTPDataError(554, b"rejected as spam"), True),
    (smtplib.SMTPResponseException(451, b"try again later"), False),
    (smtplib.SMTPSenderRefused(553, b"sender not allowed", "pccc@x.vn"), True),
    (smtplib.SMTPServerDisconnected("connection lost"), False),
    (smtplib.SMTPConnectError(421, b"service not available"), False),
    (ConnectionRefusedError("refused"), False),
    (TimeoutError("timed out"), False),
])
def test_phan_loai_loi_gui_thu(error, permanent):
    fake = make_fake_smtp(fail_at="send", error=error)
    with pytest.raises(MailError) as info:
        SmtpMailer(settings(), smtp_class=fake).send("a@x.vn", "s", "b")
    assert info.value.permanent is permanent
    assert str(info.value)


def test_sai_tai_khoan_smtp_la_loi_vinh_vien_va_khong_lo_mat_khau():
    error = smtplib.SMTPAuthenticationError(535, b"Username and Password not accepted")
    fake = make_fake_smtp(fail_at="login", error=error)
    with pytest.raises(MailError) as info:
        SmtpMailer(settings(username="u", password="mat-khau-bi-mat"), smtp_class=fake).send(
            "a@x.vn", "s", "b")
    assert info.value.permanent is True
    assert "535" in str(info.value) and "mat-khau-bi-mat" not in str(info.value)


def test_may_chu_khong_ho_tro_starttls_la_loi_vinh_vien():
    fake = make_fake_smtp(fail_at="starttls", error=smtplib.SMTPNotSupportedError("STARTTLS"))
    with pytest.raises(MailError) as info:
        SmtpMailer(settings(use_starttls=True), smtp_class=fake).send("a@x.vn", "s", "b")
    assert info.value.permanent is True


def test_khong_ket_noi_duoc_la_loi_tam():
    fake = make_fake_smtp(fail_at="connect", error=OSError("Network is unreachable"))
    with pytest.raises(MailError) as info:
        SmtpMailer(settings(), smtp_class=fake).send("a@x.vn", "s", "b")
    assert info.value.permanent is False and "Network is unreachable" in str(info.value)


@pytest.mark.parametrize("field", ["to", "subject"])
def test_chen_header_bang_xuong_dong_bi_chan_truoc_khi_ket_noi(field):
    fake = make_fake_smtp()
    args = {"to": "a@x.vn", "subject": "tiêu đề"}
    args[field] = "a\r\nBcc: ke-xau@x.vn"
    with pytest.raises(MailError) as info:
        SmtpMailer(settings(), smtp_class=fake).send(args["to"], args["subject"], "b")
    assert info.value.permanent is True and fake.instances == []


# ============================================================ quy tắc thuần
@pytest.mark.parametrize("address,ok", [
    ("a@x.vn", True), ("nguyen.van-a+tag@mail.example.com", True),
    ("", False), ("khong-co-a-cong", False), ("a@x", False), ("a b@x.vn", False),
    ("a@x.vn, b@x.vn", False), ("a@x.vn;b@x.vn", False), ("<a@x.vn>", False),
    ("a@x.vn\nBcc: b@x.vn", False), ("a" * 251 + "@x.vn", False),
])
def test_kiem_tra_dia_chi_email(address, ok):
    assert rules.is_valid_email(address) is ok


def test_phat_hien_xuong_dong():
    assert rules.has_line_break("a\nb") and rules.has_line_break("a\rb")
    assert not rules.has_line_break("một dòng")


def test_thoi_gian_cho_gui_lai_tang_gap_doi_va_co_tran():
    assert [rules.retry_wait_minutes(n) for n in (1, 2, 3, 4)] == [5, 10, 20, 40]
    assert rules.retry_wait_minutes(1, 10) == 10 and rules.retry_wait_minutes(0) == 5
    assert rules.retry_wait_minutes(30) == rules.MAX_RETRY_WAIT_MINUTES


NOW = datetime(2026, 12, 11, 8, 0, 0)


def test_sau_loi_tam_thi_hen_gui_lai():
    assert rules.after_failure(1, 3, False, NOW) == (rules.PENDING, NOW + timedelta(minutes=5))
    assert rules.after_failure(2, 3, False, NOW, 10) == (rules.PENDING, NOW + timedelta(minutes=20))


def test_het_so_lan_thu_thi_failed():
    assert rules.after_failure(3, 3, False, NOW) == (rules.FAILED, None)
    assert rules.after_failure(5, 3, False, NOW) == (rules.FAILED, None)


def test_loi_vinh_vien_thi_failed_ngay_lan_dau():
    assert rules.after_failure(1, 3, True, NOW) == (rules.FAILED, None)


def test_gop_trang_thai_nhieu_thu():
    assert rules.overall_status([]) is None
    assert rules.overall_status(["SENT", "SENT"]) == "SENT"
    assert rules.overall_status(["SENT", "FAILED"]) == "FAILED"
    assert rules.overall_status(["FAILED", "PENDING", "SENT"]) == "PENDING"


ALERTS = [
    {"type": "MAINTENANCE_DUE_SOON", "message": "Thiết bị SAP-TOI sắp tới hạn bảo dưỡng"},
    {"type": "MAINTENANCE_OVERDUE", "message": "Thiết bị QUA-HAN quá hạn bảo dưỡng 3 ngày"},
    {"type": "CERTIFICATE_EXPIRED", "message": "Giấy kiểm định của KD-HET-HAN đã hết hạn"},
]


def test_thu_tong_hop_canh_bao_xep_nhom_va_dem_so_luong():
    subject, body = rules.build_alert_digest(ALERTS, date(2026, 12, 11))
    assert subject == "[PCCC] 3 cảnh báo thiết bị ngày 11/12/2026"
    assert "Tổng: 3 cảnh báo." in body
    assert body.index("Bảo dưỡng quá hạn (1):") < body.index("Bảo dưỡng sắp tới hạn (1):")
    assert body.index("Bảo dưỡng sắp tới hạn (1):") < body.index("Giấy kiểm định hết hạn (1):")
    assert "Giấy kiểm định sắp hết hạn" not in body
    for alert in ALERTS:
        assert f"- {alert['message']}" in body
    assert body.endswith("\n")


def test_thu_tong_hop_cat_bot_khi_qua_nhieu_canh_bao():
    many = [{"type": "MAINTENANCE_OVERDUE", "message": f"Thiết bị TB-{i}"}
            for i in range(rules.MAX_DIGEST_LINES + 25)]
    _, body = rules.build_alert_digest(many, date(2026, 12, 11))
    assert body.count("\n- ") == rules.MAX_DIGEST_LINES
    assert "... và 25 cảnh báo khác" in body
