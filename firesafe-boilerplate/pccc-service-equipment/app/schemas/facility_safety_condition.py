from datetime import datetime
from typing import Optional

from .common import ComplianceStatus, NaiveDateTime, Str500, Strict, partial


class FacilitySafetyConditionCreate(Strict):
    facility_id: int
    safety_condition_id: int
    compliance_status: ComplianceStatus = "NOT_ASSESSED"
    assessed_at: Optional[NaiveDateTime] = None
    assessed_by: Optional[int] = None
    note: Optional[str] = None
    evidence_url: Optional[Str500] = None


# Mỗi cặp (cơ sở, điều kiện) chỉ có một bản ghi nên không đổi hai khóa này
FacilitySafetyConditionUpdate = partial(
    FacilitySafetyConditionCreate, "FacilitySafetyConditionUpdate",
    exclude=("facility_id", "safety_condition_id"),
)


class FacilitySafetyConditionOut(FacilitySafetyConditionCreate):
    model_config = {"extra": "ignore"}
    facility_safety_condition_id: int
    created_at: datetime
