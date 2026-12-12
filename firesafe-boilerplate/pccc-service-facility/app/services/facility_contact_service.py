from app.models import FacilityContact

from . import access
from .base_service import BaseService


class FacilityContactService(BaseService):
    """CRUD người liên hệ của cơ sở.

    Mỗi cơ sở tối đa 1 đầu mối chính (is_primary): đặt một người làm đầu mối
    chính thì những người khác của cùng cơ sở tự bị bỏ cờ.
    """
    model = FacilityContact
    audit_entity = "facility_contact"
    parent_checks = {"facility_id": access.can_access_facility}
    filter_fields = ("facility_id", "is_primary")
    search_fields = ("full_name", "position", "phone", "email")

    @classmethod
    def access_conditions(cls, actor, trash=False):
        return access.facility_child_conditions(FacilityContact.facility_id, actor)

    @classmethod
    def facility_id_of(cls, db, obj):
        return obj.facility_id

    @classmethod
    def before_save(cls, db, obj, is_new):
        if obj.is_primary:
            # Khi tạo mới obj chưa có trong DB (contact_id = None) nên loại trừ không ảnh hưởng
            db.query(FacilityContact).filter(
                FacilityContact.facility_id == obj.facility_id,
                FacilityContact.contact_id != obj.contact_id,
            ).update({"is_primary": False}, synchronize_session=False)
