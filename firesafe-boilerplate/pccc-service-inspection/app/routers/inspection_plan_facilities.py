from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.common import Page, PlanFacilityStatus
from app.schemas.inspection_plan_facility import (
    InspectionPlanFacilityCreate, InspectionPlanFacilityOut, InspectionPlanFacilityUpdate,
)
from app.services import InspectionPlanFacilityService

from .common import ListParams, add_crud_routes

READ, WRITE = "inspection:read", "inspection:write"
router = APIRouter(prefix="/inspection-plan-facilities", tags=["Cơ sở trong kế hoạch"])


@router.get("", response_model=Page[InspectionPlanFacilityOut],
            summary="Danh sách cơ sở trong kế hoạch",
            dependencies=[Depends(require_permission(READ))])
def list_plan_facilities(
    params: ListParams = Depends(),
    plan_id: Optional[int] = None,
    facility_id: Optional[int] = None,
    status: Optional[PlanFacilityStatus] = None,
    scheduled_date_from: Optional[date] = None,
    scheduled_date_to: Optional[date] = None,
    db: Session = Depends(get_db),
):
    return params.run(InspectionPlanFacilityService, db, plan_id=plan_id,
                      facility_id=facility_id, status=status,
                      scheduled_date_from=scheduled_date_from,
                      scheduled_date_to=scheduled_date_to)


add_crud_routes(router, InspectionPlanFacilityService, read=READ, write=WRITE,
                out=InspectionPlanFacilityOut, create=InspectionPlanFacilityCreate,
                update=InspectionPlanFacilityUpdate)
