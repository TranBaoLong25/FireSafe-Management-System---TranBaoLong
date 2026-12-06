from app.models import FacilityType

from .base_service import BaseService


class FacilityTypeService(BaseService):
    """CRUD loại hình cơ sở (danh mục). Không xóa được loại hình đang có cơ sở sử dụng."""
    model = FacilityType
    filter_fields = ("group_name", "default_risk_level")
    search_fields = ("code", "name")

    @classmethod
    def before_delete(cls, db, obj):
        cls.ensure_no_related(obj, "facilities", "cơ sở")
