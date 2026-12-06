from datetime import datetime
from typing import Optional

from .common import NaiveDateTime, PlanStatus, Strict, Str50, Str255, partial


class InspectionPlanCreate(Strict):
    code: Str50
    name: Str255
    year: int
    quarter: Optional[int] = None  # 1-4, kiểm tra ở service
    unit_id: int
    approved_by: Optional[int] = None
    approved_at: Optional[NaiveDateTime] = None
    status: PlanStatus = "DRAFT"


InspectionPlanUpdate = partial(InspectionPlanCreate, "InspectionPlanUpdate")


class InspectionPlanOut(InspectionPlanCreate):
    model_config = {"extra": "ignore"}
    plan_id: int
    created_at: datetime
    updated_at: datetime
