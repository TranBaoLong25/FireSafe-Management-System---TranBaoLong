from app.models import Organization

from .base_service import BaseService


class OrganizationService(BaseService):
    """CRUD tổ chức/chủ cơ sở. Không xóa được tổ chức đang liên kết với cơ sở."""
    model = Organization
    search_fields = ("name", "tax_code", "business_license_no", "legal_representative")

    @classmethod
    def before_delete(cls, db, obj):
        cls.ensure_no_related(obj, "facility_owners", "liên kết với cơ sở")
