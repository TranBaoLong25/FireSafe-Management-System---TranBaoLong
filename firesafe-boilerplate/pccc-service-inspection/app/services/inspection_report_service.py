from app.models import InspectionReport

from .base_service import BaseService


class InspectionReportService(BaseService):
    """CRUD biên bản kiểm tra. Mỗi cuộc kiểm tra có tối đa 1 biên bản (409 nếu trùng)."""
    model = InspectionReport
    filter_fields = ("official_inspection_id", "status", "report_no")
    range_fields = ("report_date",)
    search_fields = ("report_no", "content", "conclusion", "facility_representative")
