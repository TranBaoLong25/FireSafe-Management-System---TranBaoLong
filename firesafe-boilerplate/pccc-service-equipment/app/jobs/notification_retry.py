"""Luồng nền gửi lại các thư lỗi tạm (UC10.09).

Mỗi NOTIFY_RETRY_INTERVAL_SECONDS giây (mặc định 60) quét các thư PENDING đã tới giờ hẹn và
thử gửi lại. Bật mặc định; đặt NOTIFY_RETRY_ENABLED=false để tắt (vd khi chạy nhiều worker
uvicorn: mỗi worker có một luồng riêng nên thư có thể bị gửi trùng, khi đó hãy tắt và gọi
POST /api/v1/notifications/retry-due từ cron).
"""
import logging
import os
import threading
from typing import Optional

from app.services.notification_service import NotificationService

log = logging.getLogger("pccc.notify")

DEFAULT_INTERVAL_SECONDS = 60.0


def run_retry_once(session_factory) -> dict:
    """Một lượt quét: mở phiên làm việc riêng, gửi lại các thư tới hạn, rồi đóng phiên."""
    db = session_factory()
    try:
        return NotificationService.retry_due(db)
    finally:
        db.close()


class RetryWorker:
    """Chạy run_retry_once định kỳ trong một luồng nền. Lỗi một lượt không làm dừng luồng."""

    def __init__(self, session_factory, interval_seconds: float):
        self.session_factory = session_factory
        self.interval = interval_seconds
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, name="notify-retry", daemon=True)

    def start(self):
        self._thread.start()

    def stop(self, timeout: float = 5):
        self._stop.set()
        if self._thread.is_alive():
            self._thread.join(timeout)

    def _loop(self):
        while not self._stop.wait(self.interval):
            try:
                run_retry_once(self.session_factory)
            except Exception:  # noqa: BLE001 - luồng nền phải sống tiếp
                log.exception("[notify] Lượt gửi lại bị lỗi, sẽ thử lại ở lượt sau")


def start_retry_worker(session_factory) -> Optional[RetryWorker]:
    """Bật luồng gửi lại nếu NOTIFY_RETRY_ENABLED khác false (mặc định bật)."""
    if os.getenv("NOTIFY_RETRY_ENABLED", "true").strip().lower() == "false":
        return None
    try:
        seconds = float(os.getenv("NOTIFY_RETRY_INTERVAL_SECONDS", DEFAULT_INTERVAL_SECONDS))
        if seconds <= 0:
            raise ValueError
    except ValueError:
        log.warning("[notify] NOTIFY_RETRY_INTERVAL_SECONDS không hợp lệ, dùng mặc định %s giây",
                    DEFAULT_INTERVAL_SECONDS)
        seconds = DEFAULT_INTERVAL_SECONDS
    worker = RetryWorker(session_factory, seconds)
    worker.start()
    log.info("[notify] Đã bật luồng gửi lại thư lỗi, chu kỳ %s giây", seconds)
    return worker
