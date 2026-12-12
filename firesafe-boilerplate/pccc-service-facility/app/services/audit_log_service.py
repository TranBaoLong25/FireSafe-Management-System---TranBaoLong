from app.models import AuditLog

from . import access
from .base_service import BaseService


class AuditLogService(BaseService):
    """Đọc nhật ký thay đổi (chỉ đọc). Chủ cơ sở chỉ thấy nhật ký của cơ sở mình
    (còn hiện); người không bị giới hạn thấy tất cả."""
    model = AuditLog
    filter_fields = ("entity_type", "entity_id", "facility_id", "actor_id", "action")
    range_fields = ("created_at",)   # ?created_at_from=&created_at_to=

    @classmethod
    def access_conditions(cls, actor, trash=False):
        if not access.is_scoped(actor):
            return []
        return [AuditLog.facility_id.in_(access.visible_facility_ids(actor))]
