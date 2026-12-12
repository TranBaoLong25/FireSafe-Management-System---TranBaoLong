from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel

from .common import ComplianceStatus, Str500, Strict


class SafetyAssessmentBody(Strict):
    """Body của PUT /safety-assessments/{facility_id}/conditions/{safety_condition_id}."""
    compliance_status: Literal["PASS", "FAIL"]
    note: Optional[str] = None
    evidence_url: Optional[Str500] = None


class SafetyAssessmentItem(BaseModel):
    safety_condition_id: int
    code: str
    name: str
    category: str
    compliance_status: ComplianceStatus
    assessed_at: Optional[datetime] = None
    assessed_by: Optional[int] = None
    note: Optional[str] = None
    evidence_url: Optional[str] = None


class SafetyAssessmentCounts(BaseModel):
    total: int
    passed: int
    failed: int
    not_assessed: int


class FacilitySafetyAssessmentOut(BaseModel):
    facility_id: int
    # FAIL: có điều kiện không đạt; PASS: đạt tất cả; INCOMPLETE: chưa đánh giá đủ
    overall_result: Literal["PASS", "FAIL", "INCOMPLETE"]
    counts: SafetyAssessmentCounts
    items: list[SafetyAssessmentItem]
