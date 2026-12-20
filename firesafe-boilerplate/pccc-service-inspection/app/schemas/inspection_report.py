from datetime import date, datetime
from typing import Optional

from .common import ReportStatus, Strict, Str100, partial


class InspectionReportCreate(Strict):
    """Lập biên bản thủ công. Trạng thái, chữ ký, thời điểm gửi do hệ thống ghi qua các API
    generate-report, sign-officer, sign-facility, refuse-facility, send."""
    official_inspection_id: int
    report_no: Str100
    report_date: date
    content: Optional[str] = None
    conclusion: Optional[str] = None


InspectionReportUpdate = partial(
    InspectionReportCreate, "InspectionReportUpdate", exclude=("official_inspection_id",)
)


class InspectionReportOut(InspectionReportCreate):
    model_config = {"extra": "ignore"}
    inspection_report_id: int
    status: ReportStatus
    generated_at: Optional[datetime] = None
    sent_at: Optional[datetime] = None
    sent_by: Optional[int] = None
    created_at: datetime
    updated_at: datetime
