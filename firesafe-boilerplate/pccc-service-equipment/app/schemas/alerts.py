from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel

from .common import EquipmentStatus

AlertType = Literal[
    "MAINTENANCE_OVERDUE", "MAINTENANCE_DUE_SOON", "CERTIFICATE_EXPIRED", "CERTIFICATE_EXPIRING",
]


class DueMaintenanceOut(BaseModel):
    """Một thiết bị quá hạn hoặc sắp tới hạn bảo dưỡng."""
    equipment_id: int
    code: str
    name: str
    facility_id: int
    equipment_type_id: int
    equipment_type_name: Optional[str] = None
    status: EquipmentStatus
    location_description: Optional[str] = None
    next_maintenance_date: date
    days_left: int  # âm = đã quá hạn bấy nhiêu ngày
    state: Literal["OVERDUE", "DUE_SOON"]


class AlertOut(BaseModel):
    type: AlertType
    severity: Literal["HIGH", "MEDIUM"]
    facility_id: int
    equipment_id: int
    equipment_code: str
    equipment_name: str
    certificate_no: Optional[str] = None
    due_date: date
    days_left: int
    message: str


class JobRunOut(BaseModel):
    """Kết quả một lần chạy tác vụ cảnh báo."""
    run_date: date  # ngày dùng để tính hạn (hôm nay theo giờ máy chủ)
    dry_run: bool
    maintenance_days: int
    certificate_days: int
    total: int
    counts: dict[str, int]
    # DRY_RUN: chỉ liệt kê; NOTHING_TO_SEND: không có gì để gửi;
    # SKIPPED_NO_URL: chưa cấu hình NOTIFICATION_URL; SENT / FAILED: kết quả gửi
    delivery: Literal["DRY_RUN", "NOTHING_TO_SEND", "SKIPPED_NO_URL", "SENT", "FAILED"]
    # Email tổng hợp qua Notification Service: SENT / PENDING (lỗi tạm, sẽ gửi lại) / FAILED;
    # None nếu không gửi (chạy thử, không có cảnh báo hoặc chưa đặt ALERT_EMAIL_TO)
    email: Optional[Literal["SENT", "PENDING", "FAILED"]] = None
    alerts: list[AlertOut]
