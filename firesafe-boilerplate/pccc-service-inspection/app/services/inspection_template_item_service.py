from app.models import InspectionTemplateItem

from .base_service import BaseService


class InspectionTemplateItemService(BaseService):
    """CRUD tiêu chí trong mẫu kiểm tra."""
    model = InspectionTemplateItem
    filter_fields = ("template_id", "item_code", "group_name", "is_critical", "answer_type")
    search_fields = ("content", "item_code", "group_name", "legal_basis")
    default_sort = ["template_id", "order_no"]
