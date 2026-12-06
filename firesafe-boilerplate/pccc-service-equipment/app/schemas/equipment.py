from datetime import date, datetime
from typing import Optional

from .common import (
    EquipmentStatus, Latitude, Longitude, Str50, Str100, Str255, Str500, Strict, partial,
)


class EquipmentCreate(Strict):
    code: Str50
    facility_id: int
    equipment_type_id: int
    name: Str255
    manufacturer: Optional[Str255] = None
    model: Optional[Str100] = None
    serial_number: Optional[Str100] = None
    location_description: Optional[Str500] = None
    latitude: Optional[Latitude] = None
    longitude: Optional[Longitude] = None
    install_date: Optional[date] = None
    manufacture_date: Optional[date] = None
    warranty_expiry_date: Optional[date] = None
    status: EquipmentStatus = "ACTIVE"
    next_maintenance_date: Optional[date] = None
    qr_code: Optional[Str500] = None


# Không cho đổi mã thiết bị và cơ sở sau khi tạo
EquipmentUpdate = partial(EquipmentCreate, "EquipmentUpdate", exclude=("code", "facility_id"))


class EquipmentStatusUpdate(Strict):
    """Body của PATCH /equipment/{id}/status (UC04.07)."""
    status: EquipmentStatus


class EquipmentOut(EquipmentCreate):
    model_config = {"extra": "ignore"}
    equipment_id: int
    created_at: datetime
    updated_at: datetime
