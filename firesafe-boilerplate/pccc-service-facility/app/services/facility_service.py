from app.errors import NotFoundError
from app.models import Facility, FacilityType

from . import access
from .base_service import BaseService


class FacilityService(BaseService):
    """CRUD cơ sở.

    - Tạo cơ sở không gửi risk_level: lấy default_risk_level của loại hình
      (loại hình cũng không có thì "low").
    - Xóa là xóa mềm (khôi phục được). Hồ sơ, tài liệu, người liên hệ... của cơ sở
      tự ẩn theo, khôi phục cơ sở thì hiện lại.
    - Mọi thay đổi được ghi nhật ký.
    - Chủ cơ sở chỉ thấy cơ sở mình sở hữu.
    - Tọa độ và quy mô đã được schema kiểm tra giới hạn.
    """
    model = Facility
    soft_delete = True
    audit_entity = "facility"
    filter_fields = (
        "facility_type_id", "management_unit_id", "risk_level", "is_fire_safety_managed",
        "province_code", "district_code", "ward_code", "status",
    )
    search_fields = ("code", "name", "address", "business_line")
    detail_relations = ("facility_type", "owners", "contacts", "dossiers", "fire_fighting_plans")

    @classmethod
    def access_conditions(cls, actor, trash=False):
        return access.facility_conditions(actor, trash)

    @classmethod
    def facility_id_of(cls, db, obj):
        return obj.facility_id

    @classmethod
    def ensure_history_access(cls, db, pk, actor):
        """Xem lịch sử: cơ sở đã xóa mềm vẫn xem được, trừ chủ cơ sở (chỉ cơ sở còn hiện)."""
        exists = db.query(Facility.facility_id).filter(Facility.facility_id == pk).first()
        if exists is None or (access.is_scoped(actor) and not access.can_access_facility(db, pk, actor)):
            raise NotFoundError(f"Không tìm thấy Facility id={pk}")

    @classmethod
    def before_save(cls, db, obj, is_new):
        if is_new and obj.risk_level is None:
            facility_type = db.get(FacilityType, obj.facility_type_id)
            obj.risk_level = (facility_type.default_risk_level if facility_type else None) or "low"
