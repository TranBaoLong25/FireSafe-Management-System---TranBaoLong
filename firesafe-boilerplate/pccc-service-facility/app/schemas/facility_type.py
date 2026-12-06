from typing import Optional

from .common import RiskLevel, Strict, Str50, Str255, partial


class FacilityTypeCreate(Strict):
    code: Str50
    name: Str255
    group_name: Optional[Str255] = None
    default_risk_level: Optional[RiskLevel] = None


FacilityTypeUpdate = partial(FacilityTypeCreate, "FacilityTypeUpdate")


class FacilityTypeOut(FacilityTypeCreate):
    model_config = {"extra": "ignore"}
    facility_type_id: int
