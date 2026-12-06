from app.errors import ConflictError
from app.models import Equipment, EquipmentType

from .base_service import BaseService


class EquipmentTypeService(BaseService):
    """CRUD loại thiết bị (6 nhóm hạng mục)."""
    model = EquipmentType
    filter_fields = ("category", "code")
    search_fields = ("code", "name")
    default_sort = ["code"]

    @classmethod
    def before_delete(cls, db, obj):
        in_use = db.query(Equipment).filter(
            Equipment.equipment_type_id == obj.equipment_type_id
        ).first()
        if in_use is not None:
            raise ConflictError("Loại thiết bị đang được sử dụng, không thể xóa")
