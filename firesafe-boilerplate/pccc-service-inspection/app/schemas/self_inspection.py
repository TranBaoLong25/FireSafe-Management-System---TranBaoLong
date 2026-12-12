from datetime import datetime
from typing import Optional

from .common import Strict, Str50, Str100, partial


class SelfInspectionCreate(Strict):
    inspection_id: int  # id của bản ghi cha ở `inspections` (inspection_kind = SELF)
    code: Str50
    template_id: int
    inspector_user_id: int
    period: Optional[Str100] = None
    note: Optional[str] = None


SelfInspectionUpdate = partial(SelfInspectionCreate, "SelfInspectionUpdate", exclude=("inspection_id",))


class SelfInspectionOut(SelfInspectionCreate):
    model_config = {"extra": "ignore"}
    submitted_at: Optional[datetime] = None  # chỉ đặt bởi API submit
    received_by: Optional[int] = None        # chỉ đặt bởi API receive
    received_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
