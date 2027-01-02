"""Quy tắc thuần của Notification Service (UC10.09): trạng thái gửi, gửi lại, nội dung thư.

Không đụng CSDL hay mạng, chỉ dùng thư viện chuẩn, để service và test dùng chung một cách tính.
"""
import re
from datetime import date, datetime, timedelta
from typing import Optional

# ---- Trạng thái một thư ------------------------------------------------------
PENDING = "PENDING"  # chưa gửi, hoặc đã lỗi và đang chờ gửi lại
SENT = "SENT"        # đã gửi thành công
FAILED = "FAILED"    # lỗi không gửi lại nữa (hết số lần thử hoặc lỗi vĩnh viễn)
STATUSES = (PENDING, SENT, FAILED)

# ---- Mục đích: dịch vụ dùng chung cho nhiều chức năng -------------------------
ALERT = "ALERT"                              # cảnh báo bảo dưỡng, kiểm định
INSPECTION_SCHEDULE = "INSPECTION_SCHEDULE"  # lịch kiểm tra
INSPECTION_MINUTES = "INSPECTION_MINUTES"    # biên bản
PASSWORD_RESET = "PASSWORD_RESET"            # quên mật khẩu
OTHER = "OTHER"
PURPOSES = (ALERT, INSPECTION_SCHEDULE, INSPECTION_MINUTES, PASSWORD_RESET, OTHER)

DEFAULT_MAX_ATTEMPTS = 3
DEFAULT_RETRY_BASE_MINUTES = 5
MAX_RETRY_WAIT_MINUTES = 24 * 60

_EMAIL = re.compile(r"^[^@\s<>,;]+@[^@\s<>,;]+\.[^@\s<>,;]+$")


def is_valid_email(address: str) -> bool:
    """Kiểm tra đơn giản dạng a@b.c (không có khoảng trắng, dấu phẩy, xuống dòng)."""
    return bool(address) and len(address) <= 255 and _EMAIL.match(address) is not None


def has_line_break(text: str) -> bool:
    """Chuỗi có xuống dòng thì không được đặt vào tiêu đề thư (chống chèn header)."""
    return "\r" in text or "\n" in text


def retry_wait_minutes(attempts: int, base_minutes: int = DEFAULT_RETRY_BASE_MINUTES) -> int:
    """Chờ bao nhiêu phút trước lần thử kế tiếp: base, 2*base, 4*base... tối đa 24 giờ.
    `attempts` là số lần đã thử (>= 1)."""
    wait = base_minutes * (2 ** max(attempts - 1, 0))
    return min(wait, MAX_RETRY_WAIT_MINUTES)


def after_failure(attempts: int, max_attempts: int, permanent: bool, now: datetime,
                  base_minutes: int = DEFAULT_RETRY_BASE_MINUTES) -> tuple:
    """Trạng thái sau một lần gửi lỗi: (status, next_attempt_at).

    Lỗi vĩnh viễn (địa chỉ bị từ chối, sai tài khoản SMTP...) hoặc đã hết số lần thử thì FAILED;
    ngược lại PENDING và hẹn lần thử kế tiếp.
    """
    if permanent or attempts >= max_attempts:
        return FAILED, None
    return PENDING, now + timedelta(minutes=retry_wait_minutes(attempts, base_minutes))


def overall_status(statuses: list) -> Optional[str]:
    """Gộp trạng thái của nhiều thư: có thư còn chờ -> PENDING, có thư lỗi -> FAILED, còn lại SENT."""
    if not statuses:
        return None
    if PENDING in statuses:
        return PENDING
    if FAILED in statuses:
        return FAILED
    return SENT


# ---- Thư tổng hợp cảnh báo ----------------------------------------------------
_ALERT_TITLES = (
    ("MAINTENANCE_OVERDUE", "Bảo dưỡng quá hạn"),
    ("MAINTENANCE_DUE_SOON", "Bảo dưỡng sắp tới hạn"),
    ("CERTIFICATE_EXPIRED", "Giấy kiểm định hết hạn"),
    ("CERTIFICATE_EXPIRING", "Giấy kiểm định sắp hết hạn"),
)
MAX_DIGEST_LINES = 200


def build_alert_digest(alerts: list, today: date) -> tuple:
    """(tiêu đề, nội dung) của một thư tổng hợp mọi cảnh báo trong lần quét."""
    day = today.strftime("%d/%m/%Y")
    subject = f"[PCCC] {len(alerts)} cảnh báo thiết bị ngày {day}"
    lines = [f"Cảnh báo bảo dưỡng và kiểm định thiết bị PCCC ngày {day}.",
             f"Tổng: {len(alerts)} cảnh báo.", ""]
    written = 0
    for alert_type, title in _ALERT_TITLES:
        group = [a for a in alerts if a.get("type") == alert_type]
        if not group:
            continue
        lines.append(f"{title} ({len(group)}):")
        for alert in group:
            if written >= MAX_DIGEST_LINES:
                break
            lines.append(f"- {alert.get('message', '')}")
            written += 1
        lines.append("")
    if len(alerts) > written:
        lines.append(f"... và {len(alerts) - written} cảnh báo khác, xem trong hệ thống.")
    return subject, "\n".join(lines).rstrip() + "\n"
