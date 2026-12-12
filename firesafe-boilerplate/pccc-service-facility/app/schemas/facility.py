from datetime import date, datetime
from typing import Annotated, Optional

from pydantic import Field

from .common import FacilityStatus, RiskLevel, Strict, Str20, Str50, Str255, Str500, partial

NonNegFloat = Annotated[float, Field(ge=0)]
NonNegInt = Annotated[int, Field(ge=0)]


class FacilityCreate(Strict):
    code: Str50
    name: Str255
    facility_type_id: int
    management_unit_id: Optional[int] = None
    # Bỏ trống: lấy mức nguy hiểm mặc định của loại hình cơ sở (không có thì "low")
    risk_level: Optional[RiskLevel] = None
    is_fire_safety_managed: bool = False
    address: Optional[Str500] = None
    province_code: Optional[Str20] = None
    district_code: Optional[Str20] = None
    ward_code: Optional[Str20] = None
    latitude: Optional[Annotated[float, Field(ge=-90, le=90)]] = None
    longitude: Optional[Annotated[float, Field(ge=-180, le=180)]] = None
    total_area: Optional[NonNegFloat] = None
    building_area: Optional[NonNegFloat] = None
    floors: Optional[NonNegInt] = None
    height: Optional[NonNegFloat] = None
    employee_count: Optional[NonNegInt] = None
    operation_start_date: Optional[date] = None
    business_line: Optional[Str255] = None
    status: Optional[FacilityStatus] = "active"
    created_by: Optional[int] = None
    updated_by: Optional[int] = None


FacilityUpdate = partial(FacilityCreate, "FacilityUpdate", exclude=("created_by",))


class FacilityOut(FacilityCreate):
    model_config = {"extra": "ignore"}
    facility_id: int
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None   # có giá trị = đang trong thùng rác
    deleted_by: Optional[int] = None
