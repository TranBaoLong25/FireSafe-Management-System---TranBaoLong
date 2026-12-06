from datetime import datetime
from typing import Optional

from .common import InspectionKind, Strict, Str50, Str255, partial


class InspectionTemplateCreate(Strict):
    code: Str50
    name: Str255
    inspection_kind: InspectionKind
    facility_type_id: Optional[int] = None
    version: int = 1
    is_active: bool = True


InspectionTemplateUpdate = partial(InspectionTemplateCreate, "InspectionTemplateUpdate")


class InspectionTemplateOut(InspectionTemplateCreate):
    model_config = {"extra": "ignore"}
    template_id: int
    created_at: datetime
    updated_at: datetime
