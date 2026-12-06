from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.common import Page, PlanStatus
from app.schemas.details import InspectionPlanDetail
from app.schemas.inspection_plan import (
    InspectionPlanCreate, InspectionPlanOut, InspectionPlanUpdate,
)
from app.services import InspectionPlanService

from .common import ListParams, add_crud_routes

READ, WRITE = "inspection:read", "inspection:write"
router = APIRouter(prefix="/inspection-plans", tags=["Kế hoạch kiểm tra"])


@router.get("", response_model=Page[InspectionPlanOut], summary="Danh sách kế hoạch kiểm tra",
            dependencies=[Depends(require_permission(READ))])
def list_plans(
    params: ListParams = Depends(),
    year: Optional[int] = None,
    quarter: Optional[int] = None,
    unit_id: Optional[int] = None,
    status: Optional[PlanStatus] = None,
    db: Session = Depends(get_db),
):
    return params.run(InspectionPlanService, db, year=year, quarter=quarter,
                      unit_id=unit_id, status=status)


add_crud_routes(router, InspectionPlanService, read=READ, write=WRITE,
                out=InspectionPlanOut, create=InspectionPlanCreate,
                update=InspectionPlanUpdate, detail=InspectionPlanDetail)
