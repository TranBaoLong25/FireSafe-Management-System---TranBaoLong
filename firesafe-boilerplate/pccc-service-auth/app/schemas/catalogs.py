from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field

CatalogType = Literal["LOAI_SU_CO", "MUC_DO_SU_CO", "DIA_BAN", "LOAI_CO_SO", "LOAI_TAI_LIEU"]


class CatalogIn(BaseModel):
    catalog_type: CatalogType
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=255)
    parent_id: Optional[UUID] = None
    sort_order: int = Field(0, ge=0)
