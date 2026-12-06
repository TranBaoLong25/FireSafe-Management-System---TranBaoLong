from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.common import Envelope, EquipmentStatus, Page
from app.schemas.details import EquipmentDetail
from app.schemas.equipment import (
    EquipmentCreate, EquipmentOut, EquipmentStatusUpdate, EquipmentUpdate,
)
from app.services import EquipmentService

from .common import ListParams, add_crud_routes

READ, WRITE = "equipment:read", "equipment:write"
# Inspector chỉ có quyền này (không có equipment:write): chỉ được đổi tình trạng khi kiểm tra
UPDATE_STATUS = "equipment:update_status"
router = APIRouter(prefix="/equipment", tags=["Thiết bị"])


@router.get("", response_model=Page[EquipmentOut], summary="Danh sách thiết bị",
            dependencies=[Depends(require_permission(READ))])
def list_equipment(
    params: ListParams = Depends(),
    facility_id: Optional[int] = None,
    equipment_type_id: Optional[int] = None,
    status: Optional[EquipmentStatus] = None,
    code: Optional[str] = None,
    qr_code: Optional[str] = None,
    next_maintenance_date_from: Optional[date] = None,
    next_maintenance_date_to: Optional[date] = None,
    db: Session = Depends(get_db),
):
    return params.run(EquipmentService, db, facility_id=facility_id,
                      equipment_type_id=equipment_type_id, status=status, code=code,
                      qr_code=qr_code,
                      next_maintenance_date_from=next_maintenance_date_from,
                      next_maintenance_date_to=next_maintenance_date_to)


@router.patch("/{item_id}/status", response_model=Envelope[EquipmentOut],
              summary="Cập nhật tình trạng thiết bị (UC04.07)",
              dependencies=[Depends(require_permission(UPDATE_STATUS))])
def update_equipment_status(item_id: int, body: EquipmentStatusUpdate,
                            db: Session = Depends(get_db)):
    return {"data": EquipmentService.update_status(db, item_id, body.status)}


# Không có DELETE: thiết bị có lịch sử bảo dưỡng không được xóa cứng (xóa mềm làm ở T6-18)
add_crud_routes(router, EquipmentService, read=READ, write=WRITE,
                out=EquipmentOut, create=EquipmentCreate, update=EquipmentUpdate,
                detail=EquipmentDetail, actions=("get", "create", "update"))