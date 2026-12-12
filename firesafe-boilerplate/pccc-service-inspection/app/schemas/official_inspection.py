from datetime import date, datetime
from typing import Optional

from .common import OfficialType, Strict, Str50, Str100, partial


class OfficialInspectionCreate(Strict):
    """start_time, end_time và cancel_reason do hệ thống ghi qua API start, complete, cancel."""
    inspection_id: int  # id của bản ghi cha ở `inspections` (inspection_kind = OFFICIAL)
    code: Str50
    inspection_type: OfficialType
    plan_id: Optional[int] = None
    plan_facility_id: Optional[int] = None
    template_id: Optional[int] = None  # mẫu checklist (loại OFFICIAL) dùng cho cuộc kiểm tra
    decision_no: Optional[Str100] = None
    decision_date: Optional[date] = None
    scheduled_date: Optional[date] = None
    lead_inspector_id: int
    management_unit_id: int


OfficialInspectionUpdate = partial(
    OfficialInspectionCreate, "OfficialInspectionUpdate", exclude=("inspection_id",)
)


class OfficialInspectionOut(OfficialInspectionCreate):
    model_config = {"extra": "ignore"}
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    cancel_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime
