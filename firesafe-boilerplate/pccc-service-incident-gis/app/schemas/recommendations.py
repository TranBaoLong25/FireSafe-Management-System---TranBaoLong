from datetime import date
from typing import Optional

from pydantic import BaseModel, Field


class RecommendationIn(BaseModel):
    content: str = Field(min_length=1)
    deadline: date  # không được trước hôm nay (kiểm tra ở services)


class ReportDoneIn(BaseModel):
    """Cơ sở báo đã khắc phục, kèm mô tả và ảnh minh chứng."""
    result_note: str = Field(min_length=1)
    evidence_urls: list[str] = []


class VerifyIn(BaseModel):
    passed: bool
    note: Optional[str] = None


class ExtendIn(BaseModel):
    new_deadline: date
    reason: str = Field(min_length=1)


class EscalateIn(BaseModel):
    """Không khắc phục: chuyển sang xử lý vi phạm, tạo luôn bản ghi vi phạm."""
    violation_code: str = Field(min_length=1, max_length=50)
    violation_type: str = Field(min_length=1, max_length=100)
    legal_basis: Optional[str] = None
