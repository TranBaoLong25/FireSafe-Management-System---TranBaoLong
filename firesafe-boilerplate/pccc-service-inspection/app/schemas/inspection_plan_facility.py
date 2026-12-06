from datetime import date
from typing import Optional

from .common import PlanFacilityStatus, Strict, partial


class InspectionPlanFacilityCreate(Strict):
    plan_id: int
    facility_id: int
    scheduled_date: Optional[date] = None
    status: PlanFacilityStatus = "NOT_STARTED"


InspectionPlanFacilityUpdate = partial(InspectionPlanFacilityCreate, "InspectionPlanFacilityUpdate")


class InspectionPlanFacilityOut(InspectionPlanFacilityCreate):
    model_config = {"extra": "ignore"}
    plan_facility_id: int
