from datetime import date, datetime
from typing import Optional

from .common import PlanType, Strict, Str100, partial


class FireFightingPlanCreate(Strict):
    facility_id: int
    plan_type: PlanType
    approved_date: Optional[date] = None
    approved_by: Optional[int] = None
    drill_frequency: Optional[Str100] = None
    last_drill_date: Optional[date] = None
    document_id: Optional[int] = None  # tài liệu phải thuộc hồ sơ của chính cơ sở này


FireFightingPlanUpdate = partial(FireFightingPlanCreate, "FireFightingPlanUpdate",
                                 exclude=("facility_id",))


class FireFightingPlanOut(FireFightingPlanCreate):
    model_config = {"extra": "ignore"}
    fire_fighting_plan_id: int
    created_at: datetime
    updated_at: datetime
