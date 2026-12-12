from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.auth import Actor, require_permission
from app.database import get_db
from app.permissions import AUDIT_READ, FACILITY_DELETE, FACILITY_READ, FACILITY_RESTORE, FACILITY_WRITE
from app.schemas.audit_log import AuditLogOut
from app.schemas.common import FacilityStatus, Page, RiskLevel
from app.schemas.details import FacilityDetail
from app.schemas.facility import (
    FacilityCreate, FacilityOut, FacilityUpdate,
)
from app.services import AuditLogService, FacilityService

from .common import ListParams, add_crud_routes, trash_mode

READ, WRITE, DELETE = FACILITY_READ, FACILITY_WRITE, FACILITY_DELETE
RESTORE = FACILITY_RESTORE
router = APIRouter(prefix="/facilities", tags=["Cơ sở"])


@router.get("", response_model=Page[FacilityOut], summary="Danh sách cơ sở")
def list_facilities(
    params: ListParams = Depends(),
    facility_type_id: Optional[int] = None,
    management_unit_id: Optional[int] = None,
    risk_level: Optional[RiskLevel] = None,
    is_fire_safety_managed: Optional[bool] = None,
    province_code: Optional[str] = None,
    district_code: Optional[str] = None,
    ward_code: Optional[str] = None,
    status: Optional[FacilityStatus] = None,
    db: Session = Depends(get_db),
    only_deleted: bool = Query(False, description="true: xem thùng rác (cần quyền khôi phục)"),
    actor: Actor = Depends(require_permission(READ)),
):
    return params.run(FacilityService, db, actor=actor, trash=trash_mode(only_deleted, actor, RESTORE),
        facility_type_id=facility_type_id,
        management_unit_id=management_unit_id,
        risk_level=risk_level,
        is_fire_safety_managed=is_fire_safety_managed,
        province_code=province_code,
        district_code=district_code,
        ward_code=ward_code,
        status=status,
    )


@router.get("/{item_id}/history", response_model=Page[AuditLogOut],
            summary="Lịch sử thay đổi của cơ sở (cơ sở, hồ sơ, tài liệu, người liên hệ...)")
def facility_history(
    item_id: int,
    params: ListParams = Depends(),
    entity_type: Optional[str] = None,
    action: Optional[str] = None,
    actor_id: Optional[int] = None,
    db: Session = Depends(get_db),
    actor: Actor = Depends(require_permission(AUDIT_READ)),
):
    FacilityService.ensure_history_access(db, item_id, actor)
    return params.run(AuditLogService, db, actor=actor, facility_id=item_id,
                      entity_type=entity_type, action=action, actor_id=actor_id)


add_crud_routes(router, FacilityService, read=READ, write=WRITE, delete=DELETE, restore=RESTORE,
                out=FacilityOut, create=FacilityCreate,
                update=FacilityUpdate, detail=FacilityDetail)
