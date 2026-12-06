from app.errors import ValidationError
from app.models import DocumentType, FacilityType

from .base_service import BaseService


class DocumentTypeService(BaseService):
    """CRUD loại tài liệu (danh mục). Không xóa được loại đang có tài liệu sử dụng."""
    model = DocumentType
    filter_fields = ("is_required", "has_expiry")
    search_fields = ("code", "name")

    @classmethod
    def validate(cls, db, merged, instance=None):
        ids = merged.get("applicable_facility_types")
        if not ids:
            return
        rows = db.query(FacilityType.facility_type_id).filter(
            FacilityType.facility_type_id.in_(ids)
        ).all()
        missing = set(ids) - {row[0] for row in rows}
        if missing:
            raise ValidationError(
                "Dữ liệu không hợp lệ",
                {"applicable_facility_types": f"Loại hình không tồn tại: {sorted(missing)}"},
            )

    @classmethod
    def before_delete(cls, db, obj):
        cls.ensure_no_related(obj, "documents", "tài liệu")
