from app.models import InspectionPlanFacility

from .base_service import BaseService


class InspectionPlanFacilityService(BaseService):
    """CRUD cơ sở thuộc kế hoạch kiểm tra."""
    model = InspectionPlanFacility
    filter_fields = ("plan_id", "facility_id", "status")
    range_fields = ("scheduled_date",)
