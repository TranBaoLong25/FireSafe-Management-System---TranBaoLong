from datetime import date
from typing import Optional

from .common import ItemResult, Strict, partial


class InspectionResultItemCreate(Strict):
    inspection_id: int
    template_item_id: int
    result: ItemResult
    answer_value: Optional[str] = None          # cho tiêu chí kiểu NUMBER / TEXT
    finding: Optional[str] = None               # ghi chú; bắt buộc khi FAIL (tự kiểm tra)
    recommendation: Optional[str] = None
    remediation_deadline: Optional[date] = None  # bắt buộc khi FAIL (tự kiểm tra)
    evidence_urls: Optional[list[str]] = None   # bắt buộc nếu tiêu chí yêu cầu minh chứng


InspectionResultItemUpdate = partial(
    InspectionResultItemCreate, "InspectionResultItemUpdate",
    exclude=("inspection_id", "template_item_id"),
)


class InspectionResultItemOut(InspectionResultItemCreate):
    model_config = {"extra": "ignore"}
    result_item_id: int
