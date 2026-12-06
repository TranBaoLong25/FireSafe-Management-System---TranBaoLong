from datetime import date, datetime
from typing import Optional

from .common import NaiveDateTime, OfficialType, Strict, Str50, Str100, partial


class OfficialInspectionCreate(Strict):
    inspection_id: int  # id của bản ghi cha ở `inspections` (inspection_kind = OFFICIAL)
    code: Str50
    inspection_type: OfficialType
    plan_id: Optional[int] = None
    plan_facility_id: Optional[int] = None
    decision_no: Optional[Str100] = None
    decision_date: Optional[date] = None
    scheduled_date: Optional[date] = None
    start_time: Optional[NaiveDateTime] = None
    end_time: Optional[NaiveDateTime] = None
    lead_inspector_id: int
    management_unit_id: int


OfficialInspectionUpdate = partial(
    OfficialInspectionCreate, "OfficialInspectionUpdate", exclude=("inspection_id",)
)


class OfficialInspectionOut(OfficialInspectionCreate):
    model_config = {"extra": "ignore"}
    created_at: datetime
    updated_at: datetime
