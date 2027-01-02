"""Gửi email qua SMTP bằng thư viện chuẩn (smtplib).

Cấu hình bằng biến môi trường (đọc lúc gọi, không cache):
  SMTP_HOST       địa chỉ máy chủ SMTP; để trống = chưa cấu hình (không gửi được)
  SMTP_PORT       mặc định 587 (STARTTLS) hoặc 465 nếu SMTP_USE_SSL=true
  SMTP_USERNAME / SMTP_PASSWORD   tài khoản đăng nhập; để trống nếu máy chủ không cần
  SMTP_FROM       địa chỉ người gửi; mặc định là SMTP_USERNAME
  SMTP_STARTTLS   mặc định true; đặt false cho máy chủ thử không mã hóa (vd Mailpit cổng 1025)
  SMTP_USE_SSL    true = kết nối SSL ngay từ đầu (cổng 465)
  SMTP_TIMEOUT    giây chờ kết nối, mặc định 15
"""
import logging
import os
import smtplib
import ssl
from dataclasses import dataclass
from email.message import EmailMessage
from typing import Optional

log = logging.getLogger("pccc.notify")

DEFAULT_TIMEOUT = 15.0
DEFAULT_SENDER = "pccc-equipment@localhost"


class MailError(Exception):
    """Gửi thư lỗi. permanent=True: thử lại cũng vô ích (địa chỉ bị từ chối, sai tài khoản...)."""

    def __init__(self, message: str, permanent: bool = False):
        super().__init__(message)
        self.permanent = permanent


@dataclass(frozen=True)
class SmtpSettings:
    host: str
    port: int
    username: str
    password: str
    sender: str
    use_ssl: bool
    use_starttls: bool
    timeout: float


def _bool_env(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _number_env(name: str, default, cast):
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = cast(raw)
    except ValueError:
        value = None
    if value is None or value <= 0:
        log.warning("[notify] %s=%r không hợp lệ, dùng mặc định %s", name, raw, default)
        return default
    return value


def smtp_settings() -> Optional[SmtpSettings]:
    """Cấu hình SMTP từ môi trường; None nếu chưa đặt SMTP_HOST."""
    host = (os.getenv("SMTP_HOST") or "").strip()
    if not host:
        return None
    use_ssl = _bool_env("SMTP_USE_SSL", False)
    username = (os.getenv("SMTP_USERNAME") or "").strip()
    return SmtpSettings(
        host=host,
        port=_number_env("SMTP_PORT", 465 if use_ssl else 587, int),
        username=username,
        password=os.getenv("SMTP_PASSWORD") or "",
        sender=(os.getenv("SMTP_FROM") or "").strip() or username or DEFAULT_SENDER,
        use_ssl=use_ssl,
        use_starttls=(not use_ssl) and _bool_env("SMTP_STARTTLS", True),
        timeout=_number_env("SMTP_TIMEOUT", DEFAULT_TIMEOUT, float),
    )


def _text(value) -> str:
    if isinstance(value, bytes):
        value = value.decode("utf-8", "replace")
    return str(value).strip()[:300]


class SmtpMailer:
    """Gửi từng thư một. `smtp_class` và `ssl_class` cho phép thay bằng bản giả khi test."""

    def __init__(self, settings: SmtpSettings, smtp_class=None, ssl_class=None):
        self.settings = settings
        self._smtp_class = smtp_class or smtplib.SMTP
        self._ssl_class = ssl_class or smtplib.SMTP_SSL

    def send(self, to: str, subject: str, body: str) -> None:
        """Gửi một thư văn bản. Lỗi thì ném MailError (không bao giờ ném lỗi khác)."""
        s = self.settings
        message = EmailMessage()
        try:
            message["From"] = s.sender
            message["To"] = to
            message["Subject"] = subject
            message.set_content(body)
        except ValueError as exc:  # header có xuống dòng hoặc ký tự cấm
            raise MailError(f"Nội dung thư không hợp lệ: {_text(exc)}", permanent=True) from exc

        try:
            if s.use_ssl:
                server = self._ssl_class(s.host, s.port, timeout=s.timeout,
                                         context=ssl.create_default_context())
            else:
                server = self._smtp_class(s.host, s.port, timeout=s.timeout)
            with server:
                if s.use_starttls:
                    server.starttls(context=ssl.create_default_context())
                if s.username:
                    server.login(s.username, s.password)
                server.send_message(message)
        except smtplib.SMTPRecipientsRefused as exc:
            codes = [code for code, _ in exc.recipients.values()]
            raise MailError(f"Địa chỉ nhận bị từ chối: {_text(exc.recipients)}",
                            permanent=all(code >= 500 for code in codes)) from exc
        except smtplib.SMTPAuthenticationError as exc:
            raise MailError(f"Sai tài khoản SMTP: {exc.smtp_code} {_text(exc.smtp_error)}",
                            permanent=True) from exc
        except smtplib.SMTPNotSupportedError as exc:
            raise MailError(f"Máy chủ SMTP không hỗ trợ: {_text(exc)}", permanent=True) from exc
        except smtplib.SMTPResponseException as exc:
            # 5xx: lỗi vĩnh viễn; 4xx: lỗi tạm, thử lại được
            raise MailError(f"SMTP trả lỗi {exc.smtp_code}: {_text(exc.smtp_error)}",
                            permanent=500 <= exc.smtp_code < 600) from exc
        except (smtplib.SMTPException, OSError) as exc:  # mất kết nối, hết giờ, không phân giải được tên
            raise MailError(f"Không gửi được qua SMTP: {_text(exc) or type(exc).__name__}") from exc


def get_mailer() -> Optional[SmtpMailer]:
    """Bộ gửi thư theo cấu hình hiện tại; None nếu chưa cấu hình SMTP_HOST."""
    settings = smtp_settings()
    return SmtpMailer(settings) if settings else None
