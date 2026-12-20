"""Kết quả đối chiếu cuộc kiểm tra của Công an với phiếu tự kiểm tra (UC06.05)."""
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel

from .common import ComparisonStatus


class ComparisonSelfInspection(BaseModel):
    inspection_id: int
    code: str
    inspection_date: date
    status: str
    overall_result: Optional[str] = None
    submitted_at: Optional[datetime] = None


class ComparisonItem(BaseModel):
    template_item_id: int
    item_code: Optional[str] = None
    content: str
    group_name: Optional[str] = None
    is_critical: bool
    official_result: str
    official_finding: Optional[str] = None
    self_template_item_id: Optional[int] = None
    self_result: Optional[str] = None
    self_finding: Optional[str] = None
    comparison: ComparisonStatus


class ComparisonSummary(BaseModel):
    total: int
    match: int
    self_pass_official_fail: int
    self_fail_official_pass: int
    other_difference: int
    no_self_result: int


class ComparisonOut(BaseModel):
    official_inspection_id: int
    facility_id: int
    self_inspection: Optional[ComparisonSelfInspection] = None
    items: list[ComparisonItem]
    summary: ComparisonSummary
