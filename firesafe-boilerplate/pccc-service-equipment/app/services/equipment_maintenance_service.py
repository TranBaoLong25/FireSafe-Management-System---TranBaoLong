from datetime import date, timedelta
from typing import Optional

from app.errors import ImmutableError, ValidationError
from app.models import Equipment, EquipmentMaintenance

from .base_service import BaseService, to_dict


def calc_next_maintenance_date(
    maintenance_date: date,
    next_due_date: Optional[date],
    cycle_days: Optional[int],
    current_next: Optional[date],
) -> Optional[date]:
    """Ngày bảo dưỡng kế tiếp:
      1. next_due_date nếu người dùng nhập;
      2. không thì ngày bảo dưỡng + chu kỳ của loại thiết bị;
      3. không có cả hai thì giữ nguyên ngày hiện tại."""
    if next_due_date is not None:
        return next_due_date
    if cycle_days:
        return maintenance_date + timedelta(days=cycle_days)
    return current_next


class EquipmentMaintenanceService(BaseService):
    """Lịch sử bảo dưỡng (UC04.08): chỉ xem và thêm mới, không sửa, không xóa."""
    model = EquipmentMaintenance
    filter_fields = ("equipment_id", "maintenance_type", "result")
    range_fields = ("maintenance_date",)
    search_fields = ("performed_by",)
    default_sort = ["-maintenance_date", "-maintenance_id"]

    @classmethod
    def validate(cls, db, merged, instance=None):
        due, done = merged.get("next_due_date"), merged.get("maintenance_date")
        if due and done and due < done:
            raise ValidationError(
                "Dữ liệu không hợp lệ",
                {"next_due_date": "Không được trước ngày bảo dưỡng"},
            )

    @classmethod
    def create(cls, db, data: dict):
        """Ghi lần bảo dưỡng và cập nhật ngày bảo dưỡng kế tiếp của thiết bị
        trong cùng một transaction."""
        cls._check_foreign_keys(db, data)
        cls.validate(db, dict(data), None)

        equipment = db.get(Equipment, data["equipment_id"])
        record = EquipmentMaintenance(**data)
        db.add(record)
        equipment.next_maintenance_date = calc_next_maintenance_date(
            data["maintenance_date"],
            data.get("next_due_date"),
            equipment.equipment_type.maintenance_cycle_days,
            equipment.next_maintenance_date,
        )
        cls._commit(db)
        return to_dict(record)

    @classmethod
    def update(cls, db, pk, data):
        raise ImmutableError("Lịch sử bảo dưỡng không được sửa")

    @classmethod
    def delete(cls, db, pk):
        raise ImmutableError("Lịch sử bảo dưỡng không được xóa")
