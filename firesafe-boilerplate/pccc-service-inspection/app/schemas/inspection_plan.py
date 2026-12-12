from datetime import datetime
from typing import Optional

from .common import NaiveDateTime, PlanStatus, Strict, Str50, Str255, partial


class InspectionPlanCreate(Strict):
    """Chỉ các trường do người dùng nhập. Trạng thái, người duyệt, thời điểm trình/duyệt/hủy
    do hệ thống ghi qua các API submit, approve, cancel."""
    code: Str50
    name: Str255
    year: int
    quarter: Optional[int] = None  # 1-4, kiểm tra ở service
    unit_id: int


InspectionPlanUpdate = partial(InspectionPlanCreate, "InspectionPlanUpdate")


class InspectionPlanOut(InspectionPlanCreate):
    model_config = {"extra": "ignore"}
    plan_id: int
    status: PlanStatus
    submitted_at: Optional[NaiveDateTime] = None
    approved_by: Optional[int] = None
    approved_at: Optional[NaiveDateTime] = None
    cancel_reason: Optional[str] = None
    cancelled_by: Optional[int] = None
    cancelled_at: Optional[NaiveDateTime] = None
    created_at: datetime
    updated_at: datetime
