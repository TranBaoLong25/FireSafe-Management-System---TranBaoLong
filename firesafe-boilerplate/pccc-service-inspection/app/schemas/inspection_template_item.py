from typing import Optional

from .common import AnswerType, Strict, Str150, partial


class InspectionTemplateItemCreate(Strict):
    template_id: int
    order_no: int
    content: str
    group_name: Optional[Str150] = None
    legal_basis: Optional[str] = None
    is_critical: bool = False
    require_evidence: bool = False
    answer_type: AnswerType = "PASS_FAIL"


InspectionTemplateItemUpdate = partial(InspectionTemplateItemCreate, "InspectionTemplateItemUpdate")


class InspectionTemplateItemOut(InspectionTemplateItemCreate):
    model_config = {"extra": "ignore"}
    template_item_id: int
