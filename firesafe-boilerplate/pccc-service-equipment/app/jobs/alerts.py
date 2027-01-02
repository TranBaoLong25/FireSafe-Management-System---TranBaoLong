"""Tác vụ định kỳ cảnh báo (UC04 gửi sang UC10):
  - thiết bị quá hạn hoặc sắp tới hạn bảo dưỡng;
  - giấy kiểm định đã hết hạn hoặc sắp hết hạn.

Ba cách chạy:
  1. Tự động trong service: đặt ALERT_JOB_ENABLED=true (chạy mỗi ALERT_JOB_INTERVAL_HOURS giờ).
  2. Dòng lệnh / cron:  python -m app.jobs.alerts [--dry-run] [--today YYYY-MM-DD]
  3. Gọi tay:  POST /api/v1/jobs/alerts/run

Mỗi lần chạy ghi log (logger "pccc.alerts") theo từng cảnh báo và một dòng tổng kết.
Cảnh báo được gửi bằng một request POST (JSON) tới NOTIFICATION_URL nếu có cấu hình, và/hoặc
bằng một email tổng hợp tới ALERT_EMAIL_TO (qua Notification Service, UC10.09); nếu không cấu
hình cả hai thì chỉ ghi log. Tác vụ không lưu trạng thái đã gửi: chạy lại thì
cảnh báo của thiết bị chưa xử lý sẽ được gửi lại (phù hợp chạy mỗi ngày một lần).
"""
import argparse
import json
import logging
import os
import sys
import threading
import urllib.error
import urllib.request
from collections import Counter
from datetime import date, datetime, timezone
from typing import Optional

from app.notify import rules as notify_rules
from app.services import uc04_rules as rules
from app.services.due_service import DueService
from app.services.notification_service import NotificationService

SOURCE = "pccc-service-equipment"
DEFAULT_MAINTENANCE_DAYS = 30   # cảnh báo bảo dưỡng trước 30 ngày
DEFAULT_CERTIFICATE_DAYS = 60   # cảnh báo kiểm định trước 60 ngày (gia hạn giấy thường lâu hơn)
DEFAULT_INTERVAL_HOURS = 24

log = logging.getLogger("pccc.alerts")


# ------------------------------------------------------------------ cấu hình
def _int_env(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = int(raw)
    except ValueError:
        value = -1
    if value < 0:
        log.warning("[alerts] %s=%r không hợp lệ (cần số nguyên >= 0), dùng mặc định %s",
                    name, raw, default)
        return default
    return value


def read_settings() -> tuple:
    """(số ngày cảnh báo bảo dưỡng, số ngày cảnh báo kiểm định) theo biến môi trường."""
    return (
        _int_env("ALERT_MAINTENANCE_DAYS", DEFAULT_MAINTENANCE_DAYS),
        _int_env("ALERT_CERTIFICATE_DAYS", DEFAULT_CERTIFICATE_DAYS),
    )


# ------------------------------------------------------------------ nghiệp vụ
def build_alerts(db, *, today: date, maintenance_days: int, certificate_days: int) -> list:
    """Danh sách cảnh báo: bảo dưỡng trước, kiểm định sau, mỗi nhóm sắp theo hạn tăng dần.

    Chỉ xét thiết bị đang hoạt động (ACTIVE): thiết bị hỏng hoặc cần thay thế đã có tình
    trạng riêng, không cần nhắc bảo dưỡng định kỳ.
    """
    maintenance, _ = DueService.list_maintenance_due(
        db, today=today, days=maintenance_days, status="ACTIVE")
    certificates = DueService.list_certificates_expiring(
        db, today=today, days=certificate_days, status="ACTIVE")
    return ([rules.maintenance_alert(r) for r in maintenance]
            + [rules.certificate_alert(r) for r in certificates])


def deliver(alerts: list, url: str, token: Optional[str] = None, timeout: float = 10) -> bool:
    """Gửi toàn bộ cảnh báo trong một request POST. Trả True nếu nhận mã 2xx.
    Lỗi mạng hoặc mã khác 2xx chỉ ghi log và trả False, không ném ngoại lệ."""
    if not url.lower().startswith(("http://", "https://")):
        log.error("[alerts] NOTIFICATION_URL phải bắt đầu bằng http:// hoặc https://")
        return False
    payload = {
        "source": SOURCE,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "alerts": alerts,
    }
    request = urllib.request.Request(
        url, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"), method="POST",
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            ok = 200 <= response.status < 300
            if not ok:
                log.error("[alerts] Nơi nhận trả mã %s", response.status)
            return ok
    except (OSError, ValueError) as exc:  # URLError và HTTPError đều là OSError
        log.error("[alerts] Gửi cảnh báo thất bại: %s", exc)
        return False


def email_recipients() -> list:
    """Danh sách người nhận thư cảnh báo từ ALERT_EMAIL_TO (cách nhau bằng dấu phẩy hoặc chấm phẩy)."""
    raw = os.getenv("ALERT_EMAIL_TO") or ""
    return [a.strip() for a in raw.replace(";", ",").split(",") if a.strip()]


def send_digest_email(session_factory, alerts: list, recipients: list, today: date) -> str:
    """Gửi một thư tổng hợp mọi cảnh báo qua Notification Service.
    Trả SENT / PENDING (lỗi tạm, sẽ gửi lại) / FAILED. Không ném lỗi ra ngoài."""
    subject, body = notify_rules.build_alert_digest(alerts, today)
    db = session_factory()
    try:
        entries = NotificationService.send_email(
            db, to=recipients, subject=subject, body=body, purpose=notify_rules.ALERT,
            source=SOURCE, reference=f"alerts-{today.isoformat()}")
        return notify_rules.overall_status([e["status"] for e in entries]) or "FAILED"
    except Exception:  # noqa: BLE001 - tác vụ định kỳ không được chết vì gửi thư
        log.exception("[alerts] Không ghi nhận được email cảnh báo")
        return "FAILED"
    finally:
        db.close()


def run_once(session_factory, *, today: Optional[date] = None,
             maintenance_days: Optional[int] = None, certificate_days: Optional[int] = None,
             dry_run: bool = False, notification_url: Optional[str] = None) -> dict:
    """Quét một lần, ghi log và (nếu không dry_run) gửi cảnh báo. Trả về bản tóm tắt."""
    default_maintenance, default_certificate = read_settings()
    today = today or date.today()
    maintenance_days = default_maintenance if maintenance_days is None else maintenance_days
    certificate_days = default_certificate if certificate_days is None else certificate_days
    url = os.getenv("NOTIFICATION_URL") if notification_url is None else notification_url
    url = (url or "").strip()

    log.info("[alerts] Bắt đầu: ngày=%s, cảnh báo bảo dưỡng trước %s ngày, kiểm định trước %s ngày%s",
             today.isoformat(), maintenance_days, certificate_days,
             ", chế độ chạy thử (không gửi)" if dry_run else "")

    db = session_factory()
    try:
        alerts = build_alerts(db, today=today, maintenance_days=maintenance_days,
                              certificate_days=certificate_days)
    finally:
        db.close()

    for a in alerts:
        log.info("[alerts] %s | %s | %s", a["type"], a["equipment_code"], a["message"])

    counts = Counter(a["type"] for a in alerts)
    counts = {t: counts.get(t, 0) for t in rules.ALERT_TYPES}

    if dry_run:
        delivery = "DRY_RUN"
    elif not alerts:
        delivery = "NOTHING_TO_SEND"
    elif not url:
        delivery = "SKIPPED_NO_URL"
        if not email_recipients():
            log.warning("[alerts] Chưa cấu hình NOTIFICATION_URL hay ALERT_EMAIL_TO nên chỉ ghi log, "
                        "không gửi đi")
    else:
        delivery = "SENT" if deliver(alerts, url, os.getenv("NOTIFICATION_TOKEN")) else "FAILED"

    # Email tổng hợp (UC10.09): gửi thêm khi có người nhận, kể cả khi đã gửi qua NOTIFICATION_URL
    email = None
    recipients = email_recipients()
    if alerts and recipients and not dry_run:
        email = send_digest_email(session_factory, alerts, recipients, today)

    log.info(
        "[alerts] Kết thúc: tổng=%s (bảo dưỡng quá hạn=%s, bảo dưỡng sắp tới hạn=%s, "
        "kiểm định hết hạn=%s, kiểm định sắp hết hạn=%s), gửi=%s%s",
        len(alerts), counts[rules.MAINTENANCE_OVERDUE], counts[rules.MAINTENANCE_DUE_SOON],
        counts[rules.CERTIFICATE_EXPIRED], counts[rules.CERTIFICATE_EXPIRING], delivery,
        f", email={email}" if email else "",
    )
    return {
        "run_date": today,
        "dry_run": dry_run,
        "maintenance_days": maintenance_days,
        "certificate_days": certificate_days,
        "total": len(alerts),
        "counts": counts,
        "delivery": delivery,
        "email": email,
        "alerts": alerts,
    }


# ------------------------------------------------------------------ chạy nền
class AlertScheduler:
    """Chạy run_once định kỳ trong một luồng nền. Lỗi một lần chạy không làm dừng luồng.

    Lưu ý: nếu chạy uvicorn với nhiều worker thì mỗi worker có một luồng riêng và cảnh báo
    bị gửi nhiều lần. Khi đó hãy tắt ALERT_JOB_ENABLED và dùng cron gọi
    `python -m app.jobs.alerts`.
    """

    def __init__(self, session_factory, interval_seconds: float, run_at_start: bool = True):
        self.session_factory = session_factory
        self.interval = interval_seconds
        self.run_at_start = run_at_start
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, name="alert-scheduler", daemon=True)

    def start(self):
        self._thread.start()

    def stop(self, timeout: float = 5):
        self._stop.set()
        if self._thread.is_alive():
            self._thread.join(timeout)

    def _loop(self):
        if not self.run_at_start and self._stop.wait(self.interval):
            return
        while not self._stop.is_set():
            try:
                run_once(self.session_factory)
            except Exception:  # noqa: BLE001 - luồng nền phải sống tiếp
                log.exception("[alerts] Tác vụ lỗi, sẽ thử lại ở lần chạy sau")
            if self._stop.wait(self.interval):
                return


def start_scheduler(session_factory) -> Optional[AlertScheduler]:
    """Bật chạy nền nếu ALERT_JOB_ENABLED=true; mặc định tắt."""
    if os.getenv("ALERT_JOB_ENABLED", "false").strip().lower() != "true":
        return None
    try:
        hours = float(os.getenv("ALERT_JOB_INTERVAL_HOURS", DEFAULT_INTERVAL_HOURS))
        if hours <= 0:
            raise ValueError
    except ValueError:
        log.warning("[alerts] ALERT_JOB_INTERVAL_HOURS không hợp lệ, dùng mặc định %s giờ",
                    DEFAULT_INTERVAL_HOURS)
        hours = DEFAULT_INTERVAL_HOURS
    scheduler = AlertScheduler(session_factory, interval_seconds=hours * 3600)
    scheduler.start()
    log.info("[alerts] Đã bật tác vụ định kỳ, chu kỳ %s giờ", hours)
    return scheduler


# ------------------------------------------------------------------ dòng lệnh
def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m app.jobs.alerts",
        description="Quét thiết bị tới hạn bảo dưỡng và giấy kiểm định sắp hết hạn, rồi gửi cảnh báo.")
    parser.add_argument("--dry-run", action="store_true", help="chỉ liệt kê và ghi log, không gửi")
    parser.add_argument("--today", type=date.fromisoformat, default=None,
                        help="tính hạn theo ngày này (YYYY-MM-DD), mặc định là hôm nay")
    args = parser.parse_args(argv)

    try:  # đọc file .env nếu có (python-dotenv đi kèm uvicorn[standard])
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass

    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    from sqlalchemy.orm import sessionmaker

    from app import models  # noqa: F401  (đăng ký model vào metadata)
    from app.config import database_url
    from app.database import make_engine

    engine = make_engine(database_url())
    try:
        run_once(sessionmaker(bind=engine), today=args.today, dry_run=args.dry_run)
    finally:
        engine.dispose()
    return 0


if __name__ == "__main__":
    sys.exit(main())
