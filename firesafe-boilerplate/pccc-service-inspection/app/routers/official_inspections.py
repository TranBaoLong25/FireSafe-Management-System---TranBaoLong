from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.actions import CompleteBody, ReasonBody
from app.schemas.common import Envelope, OfficialType, Page
from app.schemas.details import OfficialInspectionDetail
from app.schemas.official_inspection import (
    OfficialInspectionCreate, OfficialInspectionOut, OfficialInspectionUpdate,
)
from app.services import OfficialInspectionService

from .common import ListParams, ParentFilters, add_crud_routes

READ, WRITE, APPROVE = "inspection:read", "inspection:write", "inspection:approve"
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
    template_id: Optional[int] = None,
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
        plan_facility_id=plan_facility_id, template_id=template_id,
        lead_inspector_id=lead_inspector_id,
        management_unit_id=management_unit_id,
        decision_date_from=decision_date_from, decision_date_to=decision_date_to,
        scheduled_date_from=scheduled_date_from, scheduled_date_to=scheduled_date_to,
        **parent.values,
    )


@router.post("/{item_id}/start", response_model=Envelope[OfficialInspectionDetail],
             summary="Bắt đầu kiểm tra (PLANNED -> IN_PROGRESS), cần đúng 1 trưởng đoàn",
             dependencies=[Depends(require_permission(WRITE))])
def start_inspection(item_id: int, db: Session = Depends(get_db)):
    return {"data": OfficialInspectionService.start(db, item_id)}


@router.post("/{item_id}/complete", response_model=Envelope[OfficialInspectionDetail],
             summary="Kết thúc kiểm tra (IN_PROGRESS -> COMPLETED), kèm kết luận chung",
             dependencies=[Depends(require_permission(WRITE))])
def complete_inspection(item_id: int, body: CompleteBody, db: Session = Depends(get_db)):
    return {"data": OfficialInspectionService.complete(db, item_id, body.overall_result)}


@router.post("/{item_id}/cancel", response_model=Envelope[OfficialInspectionDetail],
             summary="Hủy cuộc kiểm tra, bắt buộc có lý do",
             dependencies=[Depends(require_permission(APPROVE))])
def cancel_inspection(item_id: int, body: ReasonBody, db: Session = Depends(get_db)):
    return {"data": OfficialInspectionService.cancel(db, item_id, body.reason)}


add_crud_routes(router, OfficialInspectionService, read=READ, write=WRITE,
                out=OfficialInspectionOut, create=OfficialInspectionCreate,
                update=OfficialInspectionUpdate, detail=OfficialInspectionDetail)
