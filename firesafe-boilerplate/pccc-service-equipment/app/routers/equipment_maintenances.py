from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.common import MaintenanceResult, MaintenanceType, Page
from app.schemas.equipment_maintenance import (
    EquipmentMaintenanceCreate, EquipmentMaintenanceOut,
)
from app.services import EquipmentMaintenanceService

from .common import ListParams, add_crud_routes

READ, WRITE = "equipment:read", "equipment:write"
router = APIRouter(prefix="/equipment-maintenances", tags=["Lịch sử bảo dưỡng"])


@router.get("", response_model=Page[EquipmentMaintenanceOut],
            summary="Danh sách lịch sử bảo dưỡng",
            dependencies=[Depends(require_permission(READ))])
def list_equipment_maintenances(
    params: ListParams = Depends(),
    equipment_id: Optional[int] = None,
    maintenance_type: Optional[MaintenanceType] = None,
    result: Optional[MaintenanceResult] = None,
    maintenance_date_from: Optional[date] = None,
    maintenance_date_to: Optional[date] = None,
    db: Session = Depends(get_db),
):
    return params.run(EquipmentMaintenanceService, db, equipment_id=equipment_id,
                      maintenance_type=maintenance_type, result=result,
                      maintenance_date_from=maintenance_date_from,
                      maintenance_date_to=maintenance_date_to)


# Chỉ xem và thêm mới. Lịch sử bảo dưỡng không sửa, không xóa (đặc tả UC04):
# không đăng ký PUT/PATCH/DELETE nên các lệnh đó trả 405.
# POST tạo lần bảo dưỡng và tự cập nhật ngày bảo dưỡng kế tiếp của thiết bị.
add_crud_routes(router, EquipmentMaintenanceService, read=READ, write=WRITE,
                out=EquipmentMaintenanceOut, create=EquipmentMaintenanceCreate,
                actions=("get", "create"))