from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import Actor, require_permission
from app.database import get_db
from app.permissions import AUDIT_READ
from app.schemas.audit_log import AuditLogOut
from app.schemas.common import Envelope, Page
from app.services import AuditLogService

from .common import ListParams

router = APIRouter(prefix="/audit-logs", tags=["Nhật ký thay đổi"])


@router.get("", response_model=Page[AuditLogOut], summary="Danh sách nhật ký thay đổi")
def list_audit_logs(
    params: ListParams = Depends(),
    entity_type: Optional[str] = None,
    entity_id: Optional[int] = None,
    facility_id: Optional[int] = None,
    actor_id: Optional[int] = None,
    action: Optional[str] = None,
    created_at_from: Optional[str] = None,
    created_at_to: Optional[str] = None,
    db: Session = Depends(get_db),
    actor: Actor = Depends(require_permission(AUDIT_READ)),
):
    return params.run(
        AuditLogService, db, actor=actor, entity_type=entity_type, entity_id=entity_id,
        facility_id=facility_id, actor_id=actor_id, action=action,
        created_at_from=created_at_from, created_at_to=created_at_to,
    )


@router.get("/{item_id}", response_model=Envelope[AuditLogOut], summary="Xem một dòng nhật ký")
def get_audit_log(item_id: int, db: Session = Depends(get_db),
                  actor: Actor = Depends(require_permission(AUDIT_READ))):
    return {"data": AuditLogService.get_by_id(db, item_id, actor)}
