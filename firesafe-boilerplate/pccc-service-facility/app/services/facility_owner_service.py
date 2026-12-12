from app.errors import ValidationError
from app.models import FacilityOwner

from . import access
from .base_service import BaseService


class FacilityOwnerService(BaseService):
    """CRUD liên kết cơ sở - tổ chức/cá nhân chịu trách nhiệm."""
    model = FacilityOwner
    audit_entity = "facility_owner"
    parent_checks = {"facility_id": access.can_access_facility}
    filter_fields = ("facility_id", "organization_id", "owner_user_id", "role")

    @classmethod
    def access_conditions(cls, actor, trash=False):
        return access.facility_child_conditions(FacilityOwner.facility_id, actor)

    @classmethod
    def facility_id_of(cls, db, obj):
        return obj.facility_id

    @classmethod
    def validate(cls, db, merged, instance=None):
        errors = {}
        if merged.get("organization_id") is None and merged.get("owner_user_id") is None:
            errors["organization_id"] = "Phải có organization_id hoặc owner_user_id"
        from_date, to_date = merged.get("from_date"), merged.get("to_date")
        if from_date and to_date and to_date < from_date:
            errors["to_date"] = "Không được trước from_date"
        if errors:
            raise ValidationError("Dữ liệu không hợp lệ", errors)
