from datetime import datetime
from typing import Annotated, Literal, Optional

from pydantic import AfterValidator, BaseModel, Field, StringConstraints

from app.notify import rules

from .common import Str100, Strict

NotificationStatus = Literal["PENDING", "SENT", "FAILED"]
NotificationPurpose = Literal[
    "ALERT", "INSPECTION_SCHEDULE", "INSPECTION_MINUTES", "PASSWORD_RESET", "OTHER",
]


def _check_email(value: str) -> str:
    value = value.strip()
    if not rules.is_valid_email(value):
        raise ValueError("Địa chỉ email không hợp lệ")
    return value


def _check_subject(value: str) -> str:
    if rules.has_line_break(value):
        raise ValueError("Tiêu đề không được xuống dòng")
    value = value.strip()
    if not value:
        raise ValueError("Tiêu đề không được để trống")
    return value


Email = Annotated[str, AfterValidator(_check_email)]
Subject = Annotated[str, StringConstraints(min_length=1, max_length=255), AfterValidator(_check_subject)]


class EmailSend(Strict):
    """Yêu cầu gửi một thư tới một hay nhiều người; mỗi người nhận có một dòng nhật ký riêng."""
    to: list[Email] = Field(min_length=1, max_length=20)
    subject: Subject
    body: Annotated[str, StringConstraints(min_length=1, max_length=20000)]
    purpose: NotificationPurpose = "OTHER"
    source: Optional[Str100] = None     # ai gọi, vd "pccc-service-auth"
    reference: Optional[Str100] = None  # mã đối tượng liên quan, vd mã biên bản


class NotificationOut(BaseModel):
    """Một dòng nhật ký. Không trả nội dung thư (có thể chứa liên kết đặt lại mật khẩu)."""
    notification_id: int
    channel: str
    purpose: NotificationPurpose
    source: Optional[str] = None
    reference: Optional[str] = None
    recipient: str
    subject: str
    status: NotificationStatus
    attempts: int
    max_attempts: int
    last_error: Optional[str] = None
    next_attempt_at: Optional[datetime] = None
    sent_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class RetryRunOut(BaseModel):
    """Kết quả một lần quét các thư đang chờ gửi lại."""
    processed: int
    sent: int
    pending: int
    failed: int
