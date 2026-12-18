from datetime import date, datetime
from decimal import Decimal
from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class IncidentIn(BaseModel):
    """UC08 – sự cố cháy, nổ, cứu nạn cứu hộ."""
    code: str = Field(min_length=1, max_length=50)
    incident_type: Literal["CHÁY", "NỔ", "CNCH", "SỰ_CỐ_KHÁC"]
    facility_id: Optional[int] = Field(None, gt=0)
    occurred_at: datetime
    reported_by: Optional[UUID] = None
    address: Optional[str] = None
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    cause: Optional[str] = None
    description: Optional[str] = None
    burned_area: Optional[float] = Field(None, ge=0)
    death_count: int = Field(0, ge=0)
    injury_count: int = Field(0, ge=0)
    rescued_count: int = Field(0, ge=0)
    property_damage: Optional[Decimal] = Field(None, ge=0)
    level: Optional[Literal["NHỎ", "TRUNG_BÌNH", "LỚN", "RẤT_LỚN"]] = None
    status: Literal["TIẾP_NHẬN", "ĐANG_XỬ_LÝ", "ĐÃ_DẬP_TẮT", "ĐÃ_KẾT_LUẬN"] = "TIẾP_NHẬN"


class ResponseIn(BaseModel):
    """Lực lượng, phương tiện được điều đến sự cố."""
    unit_id: UUID
    vehicle_count: int = Field(0, ge=0)
    personnel_count: int = Field(0, ge=0)
    arrived_at: Optional[datetime] = None
    extinguished_at: Optional[datetime] = None
    note: Optional[str] = None


class InvestigationIn(BaseModel):
    investigator_id: UUID
    conclusion: Optional[str] = None
    responsibility: Optional[str] = None
    report_url: Optional[str] = None
    concluded_at: Optional[date] = None


class AttachmentIn(BaseModel):
    file_url: str = Field(min_length=1)
    file_type: Optional[str] = Field(None, max_length=30)
    description: Optional[str] = None
    uploaded_by: Optional[UUID] = None
