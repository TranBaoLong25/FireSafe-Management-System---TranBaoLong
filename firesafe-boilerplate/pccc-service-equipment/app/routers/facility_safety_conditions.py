from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.common import ComplianceStatus, Page
from app.schemas.facility_safety_condition import (
    FacilitySafetyConditionCreate, FacilitySafetyConditionOut, FacilitySafetyConditionUpdate,
)
from app.services import FacilitySafetyConditionService

from .common import ListParams, add_crud_routes

READ, WRITE = "safety:read", "safety:write"
router = APIRouter(prefix="/facility-safety-conditions", tags=["Đánh giá điều kiện an toàn của cơ sở"])


@router.get("", response_model=Page[FacilitySafetyConditionOut],
            summary="Danh sách đánh giá điều kiện an toàn của cơ sở",
            dependencies=[Depends(require_permission(READ))])
def list_facility_safety_conditions(
    params: ListParams = Depends(),
    facility_id: Optional[int] = None,
    safety_condition_id: Optional[int] = None,
    compliance_status: Optional[ComplianceStatus] = None,
    assessed_by: Optional[int] = None,
    db: Session = Depends(get_db),
):
    return params.run(FacilitySafetyConditionService, db, facility_id=facility_id,
                      safety_condition_id=safety_condition_id,
                      compliance_status=compliance_status, assessed_by=assessed_by)


add_crud_routes(router, FacilitySafetyConditionService, read=READ, write=WRITE,
                out=FacilitySafetyConditionOut, create=FacilitySafetyConditionCreate,
                update=FacilitySafetyConditionUpdate)