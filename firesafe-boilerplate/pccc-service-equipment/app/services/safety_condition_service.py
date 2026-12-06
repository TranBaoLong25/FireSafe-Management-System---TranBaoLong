from app.errors import ConflictError
from app.models import FacilitySafetyCondition, SafetyCondition

from .base_service import BaseService


class SafetyConditionService(BaseService):
    """CRUD danh mục điều kiện an toàn PCCC."""
    model = SafetyCondition
    filter_fields = ("category", "code")
    search_fields = ("code", "name", "description")
    default_sort = ["code"]

    @classmethod
    def before_delete(cls, db, obj):
        used = db.query(FacilitySafetyCondition).filter(
            FacilitySafetyCondition.safety_condition_id == obj.safety_condition_id
        ).first()
        if used is not None:
            raise ConflictError("Điều kiện đã được dùng để đánh giá cơ sở, không thể xóa")
