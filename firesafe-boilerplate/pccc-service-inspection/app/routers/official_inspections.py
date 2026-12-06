from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.common import OfficialType, Page
from app.schemas.details import OfficialInspectionDetail
from app.schemas.official_inspection import (
    OfficialInspectionCreate, OfficialInspectionOut, OfficialInspectionUpdate,
)
from app.services import OfficialInspectionService

from .common import ListParams, ParentFilters, add_crud_routes

READ, WRITE = "inspection:read", "inspection:write"
router = APIRouter(prefix="/official-inspections", tags=["Kiểm tra của Công an"])


@router.get("", response_model=Page[OfficialInspectionOut],
            summary="Danh sách cuộc kiểm tra của Công an",
            dependencies=[Depends(require_permission(READ))])
def list_official_inspections(
    params: ListParams = Depends(),
    parent: ParentFilters = Depends(),
    inspection_type: Optional[OfficialType] = None,
    plan_id: Optional[int] = None,
    plan_facility_id: Optional[int] = None,
    lead_inspector_id: Optional[int] = None,
    management_unit_id: Optional[int] = None,
    decision_date_from: Optional[date] = None,
    decision_date_to: Optional[date] = None,
    scheduled_date_from: Optional[date] = None,
    scheduled_date_to: Optional[date] = None,
    db: Session = Depends(get_db),
):
    return params.run(
        OfficialInspectionService, db, inspection_type=inspection_type, plan_id=plan_id,
        plan_facility_id=plan_facility_id, lead_inspector_id=lead_inspector_id,
        management_unit_id=management_unit_id,
        decision_date_from=decision_date_from, decision_date_to=decision_date_to,
        scheduled_date_from=scheduled_date_from, scheduled_date_to=scheduled_date_to,
        **parent.values,
    )


add_crud_routes(router, OfficialInspectionService, read=READ, write=WRITE,
                out=OfficialInspectionOut, create=OfficialInspectionCreate,
                update=OfficialInspectionUpdate, detail=OfficialInspectionDetail)
