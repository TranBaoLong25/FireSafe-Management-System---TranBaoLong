from datetime import date
from decimal import Decimal
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.findings import Severity


class ViolationIn(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    facility_id: int = Field(gt=0)  # id cơ sở bên facility-service (số nguyên)
    finding_id: Optional[UUID] = None
    violation_type: str = Field(min_length=1, max_length=100)
    description: Optional[str] = None
    legal_basis: Optional[str] = None
    severity: Severity
    detected_date: Optional[date] = None
    status: Literal["MỚI", "ĐANG_XỬ_LÝ", "ĐÃ_XỬ_LÝ", "QUÁ_HẠN"] = "MỚI"
    evidence_urls: list[str] = []


class PenaltyBody(BaseModel):
    """Quyết định xử phạt, lập qua /violations/{violation_id}/penalties."""
    decision_no: str = Field(min_length=1, max_length=100)
    decision_date: date
    penalty_form: Literal["CẢNH_CÁO", "PHẠT_TIỀN", "ĐÌNH_CHỈ"]
    fine_amount: Decimal = Field(Decimal(0), ge=0)
    payment_status: Literal["CHƯA_NỘP", "ĐÃ_NỘP", "QUÁ_HẠN"] = "CHƯA_NỘP"
    file_url: Optional[str] = None


class PenaltyIn(PenaltyBody):
    """Quyết định xử phạt, lập qua /penalties (phải ghi rõ vi phạm)."""
    violation_id: UUID
