from app.models import Facility, FacilityType

from .base_service import BaseService


class FacilityService(BaseService):
    """CRUD cơ sở.

    - Tạo cơ sở không gửi risk_level: lấy default_risk_level của loại hình
      (loại hình cũng không có thì "low").
    - Xóa cơ sở xóa luôn người liên hệ, liên kết chủ sở hữu, hồ sơ PCCC
      (kèm tài liệu) và phương án chữa cháy của cơ sở đó.
    - Tọa độ và quy mô đã được schema kiểm tra giới hạn.
    """
    model = Facility
    filter_fields = (
        "facility_type_id", "management_unit_id", "risk_level", "is_fire_safety_managed",
        "province_code", "district_code", "ward_code", "status",
    )
    search_fields = ("code", "name", "address", "business_line")
    detail_relations = ("facility_type", "owners", "contacts", "dossiers", "fire_fighting_plans")

    @classmethod
    def before_save(cls, db, obj, is_new):
        if is_new and obj.risk_level is None:
            facility_type = db.get(FacilityType, obj.facility_type_id)
            obj.risk_level = (facility_type.default_risk_level if facility_type else None) or "low"
