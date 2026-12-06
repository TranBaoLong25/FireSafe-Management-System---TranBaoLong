"""Gửi thông báo sang người nhận (vd Manager).

Mặc định chỉ ghi log. Khi chốt xong API thông báo của pccc-service-incident-gis
(HTTP nội bộ + token SERVICE), viết một lớp có phương thức
`notify(event, roles, payload)` rồi gọi `set_notifier(...)` lúc khởi động.
Lỗi khi gửi thông báo KHÔNG được làm hỏng nghiệp vụ chính.
"""
import logging

log = logging.getLogger(__name__)

SELF_INSPECTION_SUBMITTED = "SELF_INSPECTION_SUBMITTED"


class LoggingNotifier:
    def notify(self, event, roles, payload):
        log.info("NOTIFY event=%s roles=%s payload=%s", event, roles, payload)


_notifier = LoggingNotifier()


def set_notifier(notifier):
    global _notifier
    _notifier = notifier


def get_notifier():
    return _notifier


def notify_managers(event, payload):
    try:
        _notifier.notify(event, ["MANAGER"], payload)
    except Exception:  # noqa: BLE001 - không để lỗi thông báo làm hỏng nghiệp vụ
        log.exception("Gửi thông báo thất bại: event=%s", event)
