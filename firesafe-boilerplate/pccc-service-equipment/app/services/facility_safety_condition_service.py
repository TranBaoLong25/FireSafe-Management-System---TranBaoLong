from app.models import FacilitySafetyCondition

from .base_service import BaseService


class FacilitySafetyConditionService(BaseService):
    """CRUD kết quả đánh giá cơ sở theo từng điều kiện an toàn.

    Mỗi cặp (facility_id, safety_condition_id) chỉ có một bản ghi:
    tạo trùng sẽ trả 409.
    """
    model = FacilitySafetyCondition
    filter_fields = ("facility_id", "safety_condition_id", "compliance_status", "assessed_by")
    search_fields = ("note",)
