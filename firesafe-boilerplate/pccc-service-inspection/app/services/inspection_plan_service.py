from app.errors import ValidationError
from app.models import InspectionPlan

from .base_service import BaseService


class InspectionPlanService(BaseService):
    """CRUD kế hoạch kiểm tra."""
    model = InspectionPlan
    filter_fields = ("year", "quarter", "unit_id", "status")
    search_fields = ("code", "name")
    detail_relations = ("facilities",)

    @classmethod
    def validate(cls, db, merged, instance=None):
        quarter = merged.get("quarter")
        if quarter is not None and not 1 <= quarter <= 4:
            raise ValidationError("Dữ liệu không hợp lệ", {"quarter": "Phải từ 1 đến 4"})
