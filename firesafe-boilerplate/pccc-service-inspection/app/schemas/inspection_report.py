from datetime import date, datetime
from typing import Optional

from .common import ReportStatus, Strict, Str100, Str255, Str500, partial


class InspectionReportCreate(Strict):
    """Trạng thái, file đã ký, người ký, thời điểm ký do hệ thống ghi qua API sign, send."""
    official_inspection_id: int
    report_no: Str100
    report_date: date
    content: Optional[str] = None
    conclusion: Optional[str] = None
    facility_representative: Optional[Str255] = None


InspectionReportUpdate = partial(
    InspectionReportCreate, "InspectionReportUpdate", exclude=("official_inspection_id",)
)


class InspectionReportOut(InspectionReportCreate):
    model_config = {"extra": "ignore"}
    inspection_report_id: int
    status: ReportStatus
    signed_file_url: Optional[Str500] = None
    signed_by: Optional[int] = None
    signed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
