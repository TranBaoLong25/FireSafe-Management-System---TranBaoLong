from datetime import datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field

Severity = Literal["NHẸ", "TRUNG_BÌNH", "NGHIÊM_TRỌNG"]


class FindingIn(BaseModel):
    """UC07 – tồn tại PCCC phát hiện qua tự kiểm tra hoặc kiểm tra của Công an."""
    facility_id: int = Field(gt=0)  # id cơ sở bên facility-service (số nguyên)
    source_type: Literal["SELF_INSPECTION", "OFFICIAL_INSPECTION"]
    source_id: Optional[UUID] = None
    description: str = Field(min_length=1)
    severity: Severity
    recommendation: Optional[str] = None
    detected_at: Optional[datetime] = None
    status: Literal["MỚI", "ĐANG_XỬ_LÝ", "ĐÃ_KHẮC_PHỤC", "QUÁ_HẠN"] = "MỚI"
    evidence_urls: list[str] = []
