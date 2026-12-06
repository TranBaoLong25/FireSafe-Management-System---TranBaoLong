from datetime import date, datetime
from typing import Optional

from .common import Str100, Str255, Str500, Strict, partial


class EquipmentCertificateCreate(Strict):
    equipment_id: int
    certificate_no: Str100
    issued_date: Optional[date] = None
    expiry_date: Optional[date] = None
    issuing_body: Optional[Str255] = None
    file_url: Optional[Str500] = None


EquipmentCertificateUpdate = partial(
    EquipmentCertificateCreate, "EquipmentCertificateUpdate", exclude=("equipment_id",)
)


class EquipmentCertificateOut(EquipmentCertificateCreate):
    model_config = {"extra": "ignore"}
    certificate_id: int
    created_at: datetime
