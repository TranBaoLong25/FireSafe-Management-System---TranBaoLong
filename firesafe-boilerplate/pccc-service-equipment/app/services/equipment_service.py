from app.errors import ValidationError
from app.models import Equipment

from .base_service import BaseService, to_dict


class EquipmentService(BaseService):
    """CRUD thiết bị PCCC (UC04.01 - UC04.06) và cập nhật tình trạng (UC04.07)."""
    model = Equipment
    filter_fields = ("facility_id", "equipment_type_id", "status", "code", "qr_code")
    range_fields = ("next_maintenance_date",)
    search_fields = ("code", "name", "serial_number", "location_description")
    detail_relations = ("equipment_type", "certificates")

    @classmethod
    def validate(cls, db, merged, instance=None):
        manufacture, install = merged.get("manufacture_date"), merged.get("install_date")
        if manufacture and install and install < manufacture:
            raise ValidationError(
                "Dữ liệu không hợp lệ",
                {"install_date": "Không được trước ngày sản xuất"},
            )

    @classmethod
    def update_status(cls, db, pk: int, new_status: str):
        """Đổi tình trạng thiết bị: ACTIVE / BROKEN / NEEDS_REPLACEMENT.

        TODO T6-18: ghi lại mỗi lần đổi (trước / sau, ai, khi nào).
        """
        obj = cls._get_or_404(db, pk)
        obj.status = new_status
        cls._commit(db)
        return to_dict(obj)
