from sqlalchemy import select

from app.models import FacilityOwner, Organization

from . import access
from .base_service import BaseService


class OrganizationService(BaseService):
    """CRUD tổ chức/chủ cơ sở. Không xóa được tổ chức đang liên kết với cơ sở.
    Chủ cơ sở chỉ thấy tổ chức có liên kết với cơ sở của mình."""
    model = Organization
    search_fields = ("name", "tax_code", "business_license_no", "legal_representative")

    @classmethod
    def access_conditions(cls, actor, trash=False):
        if not access.is_scoped(actor):
            return []
        linked = select(FacilityOwner.organization_id).where(
            FacilityOwner.facility_id.in_(access.visible_facility_ids(actor)),
            FacilityOwner.organization_id.isnot(None),
        )
        return [Organization.organization_id.in_(linked)]

    @classmethod
    def before_delete(cls, db, obj):
        cls.ensure_no_related(obj, "facility_owners", "liên kết với cơ sở")
