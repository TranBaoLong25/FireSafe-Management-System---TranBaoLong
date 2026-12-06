from datetime import date, datetime
from typing import Optional

from .common import InspectionKind, InspectionStatus, OverallResult, Strict, partial


class InspectionCreate(Strict):
    inspection_kind: InspectionKind
    facility_id: int
    inspection_date: date
    overall_result: Optional[OverallResult] = None
    status: InspectionStatus = "DRAFT"


# inspection_kind không được đổi sau khi tạo
InspectionUpdate = partial(InspectionCreate, "InspectionUpdate", exclude=("inspection_kind",))


class InspectionOut(InspectionCreate):
    model_config = {"extra": "ignore"}
    inspection_id: int
    created_at: datetime
    updated_at: datetime
