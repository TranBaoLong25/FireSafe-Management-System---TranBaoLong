from datetime import datetime
from typing import Optional

from .common import Strict, Str20, Str50, Str100, Str120, Str255, Str500, partial


class OrganizationCreate(Strict):
    name: Str255
    tax_code: Optional[Str50] = None
    business_license_no: Optional[Str100] = None
    legal_representative: Optional[Str255] = None
    phone: Optional[Str20] = None
    email: Optional[Str120] = None
    address: Optional[Str500] = None


OrganizationUpdate = partial(OrganizationCreate, "OrganizationUpdate")


class OrganizationOut(OrganizationCreate):
    model_config = {"extra": "ignore"}
    organization_id: int
    created_at: datetime
    updated_at: datetime
