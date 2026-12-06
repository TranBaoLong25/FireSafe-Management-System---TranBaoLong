from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from .common import MaintenanceResult, MaintenanceType, Money, Str255, Str500, Strict


class EquipmentMaintenanceCreate(Strict):
    equipment_id: int
    maintenance_date: date
    maintenance_type: MaintenanceType
    performed_by: Optional[Str255] = None
    result: Optional[MaintenanceResult] = None
    cost: Optional[Money] = None
    next_due_date: Optional[date] = None
    attachment_url: Optional[Str500] = None


# Lịch sử bảo dưỡng không sửa, không xóa nên không có schema Update


class EquipmentMaintenanceOut(EquipmentMaintenanceCreate):
    model_config = {"extra": "ignore"}
    maintenance_id: int
    cost: Optional[Decimal] = None
    created_at: datetime
