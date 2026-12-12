from app.errors import LockedError
from app.models import InspectionPlan, InspectionPlanFacility

from .base_service import BaseService


class InspectionPlanFacilityService(BaseService):
    """CRUD cơ sở thuộc kế hoạch kiểm tra.

    Danh sách cơ sở chỉ sửa được khi kế hoạch còn DRAFT. Trạng thái từng cơ sở sau đó
    do hệ thống tự chuyển (tạo, kết thúc, hủy cuộc kiểm tra).
    """
    model = InspectionPlanFacility
    filter_fields = ("plan_id", "facility_id", "status")
    range_fields = ("scheduled_date",)

    @classmethod
    def validate(cls, db, merged, instance=None):
        plan = db.get(InspectionPlan, merged["plan_id"])
        if plan.status != "DRAFT":
            raise LockedError("Kế hoạch đã trình hoặc đã duyệt, không được sửa danh sách cơ sở")

    @classmethod
    def before_delete(cls, db, obj):
        if obj.plan.status != "DRAFT":
            raise LockedError("Kế hoạch đã trình hoặc đã duyệt, không được sửa danh sách cơ sở")
