"""Notification Service (UC10.09): gửi email qua SMTP, ghi lại trạng thái từng thư,
lỗi thì hẹn gửi lại sau.

Luồng một thư:  tạo dòng nhật ký (PENDING) -> thử gửi ngay
  - thành công            -> SENT
  - lỗi tạm (mạng, 4xx)   -> PENDING, hẹn next_attempt_at (chờ 5, 10, 20... phút), tới hạn thì
                             `retry_due` (luồng nền hoặc POST /notifications/retry-due) gửi lại
  - lỗi vĩnh viễn hoặc hết số lần thử -> FAILED (có thể gửi lại tay bằng POST /{id}/retry)
  - chưa cấu hình SMTP_HOST -> FAILED ngay, không tốn lượt thử

Dùng chung cho cảnh báo, lịch kiểm tra, biên bản, quên mật khẩu: nơi gọi chỉ cần truyền `purpose`.
"""
import logging
import os
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.errors import ConflictError
from app.models import NotificationLog
from app.notify import mailer as mailer_module
from app.notify import rules
from app.notify.mailer import MailError

from .base_service import BaseService, to_dict

log = logging.getLogger("pccc.notify")

NOT_CONFIGURED = "Chưa cấu hình SMTP_HOST nên không gửi được email"
BATCH_SIZE = 50  # số thư tối đa xử lý trong một lần quét gửi lại


def utcnow() -> datetime:
    """Giờ UTC không múi giờ (cùng quy ước với các cột thời gian khác)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _int_env(name: str, default: int, low: int, high: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = int(raw)
    except ValueError:
        value = low - 1
    if not low <= value <= high:
        log.warning("[notify] %s=%r không hợp lệ (cần %s..%s), dùng mặc định %s",
                    name, raw, low, high, default)
        return default
    return value


def max_attempts() -> int:
    return _int_env("NOTIFY_MAX_ATTEMPTS", rules.DEFAULT_MAX_ATTEMPTS, 1, 10)


def retry_base_minutes() -> int:
    return _int_env("NOTIFY_RETRY_BASE_MINUTES", rules.DEFAULT_RETRY_BASE_MINUTES, 1, 1440)


class NotificationService(BaseService):
    """Xem nhật ký (BaseService) và gửi / gửi lại thư."""
    model = NotificationLog
    filter_fields = ("status", "purpose", "recipient", "source", "reference")
    search_fields = ("recipient", "subject")

    # ------------------------------------------------------------ gửi một thư
    @classmethod
    def _attempt(cls, db: Session, entry: NotificationLog, mailer, now: datetime) -> None:
        """Thử gửi một lần rồi cập nhật trạng thái. Không ném lỗi gửi thư ra ngoài."""
        entry.attempts += 1
        try:
            mailer.send(entry.recipient, entry.subject, entry.body or "")
        except MailError as exc:
            error, permanent = str(exc), exc.permanent
        except Exception as exc:  # noqa: BLE001 - lỗi lạ cũng phải ghi lại, không làm hỏng cả lô
            log.exception("[notify] Lỗi không mong đợi khi gửi tới %s", entry.recipient)
            error, permanent = f"Lỗi không mong đợi: {type(exc).__name__}", False
        else:
            entry.status = rules.SENT
            entry.sent_at = now
            entry.last_error = None
            entry.next_attempt_at = None
            if entry.purpose == rules.PASSWORD_RESET:
                entry.body = None  # không giữ liên kết đặt lại mật khẩu sau khi đã gửi
            log.info("[notify] Đã gửi #%s tới %s (%s)", entry.notification_id, entry.recipient,
                     entry.purpose)
            return

        entry.last_error = error[:500]
        entry.status, entry.next_attempt_at = rules.after_failure(
            entry.attempts, entry.max_attempts, permanent, now, retry_base_minutes())
        if entry.status == rules.FAILED:
            log.error("[notify] Gửi #%s tới %s thất bại sau %s lần: %s", entry.notification_id,
                      entry.recipient, entry.attempts, error)
            if entry.purpose == rules.PASSWORD_RESET:
                entry.body = None
        else:
            log.warning("[notify] Gửi #%s tới %s lỗi (lần %s/%s), thử lại lúc %s UTC: %s",
                        entry.notification_id, entry.recipient, entry.attempts,
                        entry.max_attempts, entry.next_attempt_at.isoformat(timespec="seconds"),
                        error)

    @classmethod
    def send_email(cls, db: Session, *, to: list, subject: str, body: str,
                   purpose: str = rules.OTHER, source: Optional[str] = None,
                   reference: Optional[str] = None, now: Optional[datetime] = None) -> list:
        """Gửi một thư tới từng địa chỉ trong `to` (bỏ địa chỉ trùng). Trả về các dòng nhật ký."""
        now = now or utcnow()
        recipients, seen = [], set()
        for address in to:
            key = address.strip().lower()
            if key and key not in seen:
                seen.add(key)
                recipients.append(address.strip())

        entries = [
            NotificationLog(channel="EMAIL", purpose=purpose, source=source, reference=reference,
                            recipient=address, subject=subject, body=body, status=rules.PENDING,
                            attempts=0, max_attempts=max_attempts())
            for address in recipients
        ]
        db.add_all(entries)
        db.commit()  # ghi nhận yêu cầu trước khi gọi mạng: có sự cố giữa chừng thì thư vẫn còn đó

        mailer = mailer_module.get_mailer()
        for entry in entries:
            if mailer is None:
                entry.status, entry.last_error = rules.FAILED, NOT_CONFIGURED
                log.error("[notify] #%s tới %s: %s", entry.notification_id, entry.recipient,
                          NOT_CONFIGURED)
            else:
                cls._attempt(db, entry, mailer, now)
            db.commit()  # lưu kết quả từng thư ngay, tránh gửi lại thư đã gửi nếu lô bị ngắt
        return [to_dict(e) for e in entries]

    # ------------------------------------------------------------ gửi lại
    @classmethod
    def retry_one(cls, db: Session, pk: int, now: Optional[datetime] = None) -> dict:
        """Gửi lại tay một thư chưa gửi được: tính lại từ đầu số lần thử."""
        entry = cls._get_or_404(db, pk)
        if entry.status == rules.SENT:
            raise ConflictError("Thư này đã gửi thành công, không cần gửi lại")
        mailer = mailer_module.get_mailer()
        if mailer is None:
            raise ConflictError(NOT_CONFIGURED)
        if entry.body is None:
            raise ConflictError("Nội dung thư đã bị xóa nên không gửi lại được")
        entry.attempts = 0
        cls._attempt(db, entry, mailer, now or utcnow())
        db.commit()
        return to_dict(entry)

    @classmethod
    def retry_due(cls, db: Session, now: Optional[datetime] = None) -> dict:
        """Gửi lại các thư PENDING đã tới giờ hẹn (tối đa BATCH_SIZE thư một lần)."""
        now = now or utcnow()
        result = {"processed": 0, "sent": 0, "pending": 0, "failed": 0}
        mailer = mailer_module.get_mailer()
        if mailer is None:
            return result
        entries = (
            db.query(NotificationLog)
            .filter(NotificationLog.status == rules.PENDING,
                    NotificationLog.next_attempt_at.isnot(None),
                    NotificationLog.next_attempt_at <= now)
            .order_by(NotificationLog.next_attempt_at, NotificationLog.notification_id)
            .limit(BATCH_SIZE)
            .all()
        )
        for entry in entries:
            cls._attempt(db, entry, mailer, now)
            db.commit()  # lưu kết quả từng thư ngay
            result["processed"] += 1
            result[{rules.SENT: "sent", rules.PENDING: "pending", rules.FAILED: "failed"}[entry.status]] += 1
        if result["processed"]:
            log.info("[notify] Gửi lại: xử lý=%s, đã gửi=%s, còn chờ=%s, lỗi hẳn=%s",
                     result["processed"], result["sent"], result["pending"], result["failed"])
        return result
