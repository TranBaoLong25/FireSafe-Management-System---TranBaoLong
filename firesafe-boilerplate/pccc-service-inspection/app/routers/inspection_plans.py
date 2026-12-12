from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission, user_id_of
from app.database import get_db
from app.schemas.actions import ReasonBody
from app.schemas.common import Envelope, Page, PlanStatus
from app.schemas.details import InspectionPlanDetail
from app.schemas.inspection_plan import (
    InspectionPlanCreate, InspectionPlanOut, InspectionPlanUpdate,
)
from app.services import InspectionPlanService

from .common import ListParams, add_crud_routes

READ, WRITE, APPROVE = "inspection:read", "inspection:write", "inspection:approve"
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


@router.post("/{item_id}/submit", response_model=Envelope[InspectionPlanDetail],
             summary="Trình lãnh đạo (DRAFT -> PENDING_APPROVAL)",
             dependencies=[Depends(require_permission(WRITE))])
def submit_plan(item_id: int, db: Session = Depends(get_db)):
    return {"data": InspectionPlanService.submit(db, item_id)}


@router.post("/{item_id}/approve", response_model=Envelope[InspectionPlanDetail],
             summary="Lãnh đạo duyệt (PENDING_APPROVAL -> APPROVED)")
def approve_plan(
    item_id: int,
    db: Session = Depends(get_db),
    user: dict = Depends(require_permission(APPROVE)),
):
    return {"data": InspectionPlanService.approve(db, item_id, user_id_of(user))}


@router.post("/{item_id}/cancel", response_model=Envelope[InspectionPlanDetail],
             summary="Lãnh đạo hủy kế hoạch, bắt buộc có lý do")
def cancel_plan(
    item_id: int,
    body: ReasonBody,
    db: Session = Depends(get_db),
    user: dict = Depends(require_permission(APPROVE)),
):
    return {"data": InspectionPlanService.cancel(db, item_id, body.reason, user_id_of(user))}


add_crud_routes(router, InspectionPlanService, read=READ, write=WRITE,
                out=InspectionPlanOut, create=InspectionPlanCreate,
                update=InspectionPlanUpdate, detail=InspectionPlanDetail)
