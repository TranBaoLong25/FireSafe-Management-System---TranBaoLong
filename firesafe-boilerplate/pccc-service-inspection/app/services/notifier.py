"""Gửi thông báo sang người nhận theo vai trò (vd Manager, chủ cơ sở).

Mặc định chỉ ghi log. Khi chốt xong API thông báo của pccc-service-incident-gis
(HTTP nội bộ + token SERVICE), viết một lớp có phương thức
`notify(event, roles, payload)` rồi gọi `set_notifier(...)` lúc khởi động.
Lỗi khi gửi thông báo KHÔNG được làm hỏng nghiệp vụ chính.
"""
import logging

log = logging.getLogger(__name__)

# Luồng tự kiểm tra
SELF_INSPECTION_SUBMITTED = "SELF_INSPECTION_SUBMITTED"   # -> MANAGER
SELF_INSPECTION_RECEIVED = "SELF_INSPECTION_RECEIVED"     # -> FACILITY_OWNER
# Luồng kế hoạch
PLAN_SUBMITTED = "PLAN_SUBMITTED"                         # -> MANAGER
PLAN_APPROVED = "PLAN_APPROVED"                           # -> INSPECTOR
PLAN_CANCELLED = "PLAN_CANCELLED"                         # -> INSPECTOR
# Luồng kiểm tra của Công an
INSPECTION_COMPLETED = "INSPECTION_COMPLETED"             # -> MANAGER
REPORT_REFUSED = "REPORT_REFUSED"                         # -> MANAGER (cơ sở từ chối ký)
REPORT_SENT = "REPORT_SENT"                               # -> FACILITY_OWNER và MANAGER (bản sao)


class LoggingNotifier:
    def notify(self, event, roles, payload):
        log.info("NOTIFY event=%s roles=%s payload=%s", event, roles, payload)


_notifier = LoggingNotifier()


def set_notifier(notifier):
    global _notifier
    _notifier = notifier


def get_notifier():
    return _notifier


def notify_roles(event, roles, payload):
    try:
        _notifier.notify(event, list(roles), payload)
    except Exception:  # noqa: BLE001 - không để lỗi thông báo làm hỏng nghiệp vụ
        log.exception("Gửi thông báo thất bại: event=%s", event)


def notify_managers(event, payload):
    notify_roles(event, ["MANAGER"], payload)
