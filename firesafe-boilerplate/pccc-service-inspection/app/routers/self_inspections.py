from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission, user_id_of
from app.database import get_db
from app.schemas.common import Envelope, Page
from app.schemas.details import SelfInspectionDetail
from app.schemas.self_inspection import (
    SelfInspectionCreate, SelfInspectionOut, SelfInspectionUpdate,
)
from app.services import SelfInspectionService

from .common import ListParams, ParentFilters, add_crud_routes

READ, WRITE = "self_inspection:read", "self_inspection:write"
router = APIRouter(prefix="/self-inspections", tags=["Tự kiểm tra"])


@router.get("", response_model=Page[SelfInspectionOut], summary="Danh sách phiếu tự kiểm tra",
            dependencies=[Depends(require_permission(READ))])
def list_self_inspections(
    params: ListParams = Depends(),
    parent: ParentFilters = Depends(),
    template_id: Optional[int] = None,
    inspector_user_id: Optional[int] = None,
    period: Optional[str] = None,
    db: Session = Depends(get_db),
):
    return params.run(SelfInspectionService, db, template_id=template_id,
                      inspector_user_id=inspector_user_id, period=period, **parent.values)


@router.post("/{item_id}/submit", response_model=Envelope[SelfInspectionDetail],
             summary="Gửi phiếu (khóa phiếu và báo cho Manager)",
             dependencies=[Depends(require_permission(WRITE))])
def submit_self_inspection(item_id: int, db: Session = Depends(get_db)):
    return {"data": SelfInspectionService.submit(db, item_id)}


@router.post("/{item_id}/receive", response_model=Envelope[SelfInspectionDetail],
             summary="Công an tiếp nhận phiếu (SUBMITTED -> RECEIVED)")
def receive_self_inspection(
    item_id: int,
    db: Session = Depends(get_db),
    user: dict = Depends(require_permission("inspection:write")),
):
    return {"data": SelfInspectionService.receive(db, item_id, user_id_of(user))}


add_crud_routes(router, SelfInspectionService, read=READ, write=WRITE,
                out=SelfInspectionOut, create=SelfInspectionCreate,
                update=SelfInspectionUpdate, detail=SelfInspectionDetail)
