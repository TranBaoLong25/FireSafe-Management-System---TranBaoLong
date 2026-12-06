from app.errors import ValidationError
from app.models import InspectionTemplate

from .base_service import BaseService


class InspectionTemplateService(BaseService):
    """CRUD mẫu kiểm tra (checklist)."""
    model = InspectionTemplate
    filter_fields = ("inspection_kind", "facility_type_id", "is_active", "code", "version")
    search_fields = ("code", "name")
    detail_relations = ("items",)

    @classmethod
    def validate(cls, db, merged, instance=None):
        if merged.get("version") is not None and merged["version"] < 1:
            raise ValidationError("Dữ liệu không hợp lệ", {"version": "Phải >= 1"})
