from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel


class AuditLogOut(BaseModel):
    """Một dòng nhật ký: ai làm gì với bản ghi nào."""
    audit_log_id: int
    entity_type: str
    entity_id: int
    facility_id: Optional[int] = None
    action: str                       # CREATE, UPDATE, DELETE, RESTORE, UPLOAD
    actor_id: Optional[int] = None
    changes: Optional[Any] = None     # UPDATE: {"trường": [cũ, mới]}
    created_at: datetime
