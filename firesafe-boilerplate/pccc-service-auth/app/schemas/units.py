from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class UnitIn(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=255)
    parent_id: Optional[UUID] = None
    level: Optional[str] = Field(None, max_length=30)
    province_code: Optional[str] = Field(None, max_length=20)
    district_code: Optional[str] = Field(None, max_length=20)
    ward_code: Optional[str] = Field(None, max_length=20)
