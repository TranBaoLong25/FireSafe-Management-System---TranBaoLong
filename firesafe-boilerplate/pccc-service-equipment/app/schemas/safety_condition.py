from typing import Optional

from .common import Str50, Str100, Str255, Strict, partial


class SafetyConditionCreate(Strict):
    code: Str50
    name: Str255
    category: Str100
    description: Optional[str] = None
    legal_basis: Optional[str] = None
    # danh sách facility_type_id áp dụng; bỏ trống = mọi loại cơ sở
    applicable_facility_types: Optional[list[int]] = None


SafetyConditionUpdate = partial(SafetyConditionCreate, "SafetyConditionUpdate")


class SafetyConditionOut(SafetyConditionCreate):
    model_config = {"extra": "ignore"}
    safety_condition_id: int
