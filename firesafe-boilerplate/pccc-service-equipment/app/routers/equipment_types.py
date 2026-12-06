from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.common import EquipmentGroup, Page
from app.schemas.equipment_type import (
    EquipmentTypeCreate, EquipmentTypeOut, EquipmentTypeUpdate,
)
from app.services import EquipmentTypeService

from .common import ListParams, add_crud_routes

# Mọi người dùng có quyền xem thiết bị đều xem được danh mục loại; chỉ ADMIN được ghi
READ, WRITE = "equipment:read", "equipment_type:write"
router = APIRouter(prefix="/equipment-types", tags=["Loại thiết bị"])


@router.get("", response_model=Page[EquipmentTypeOut], summary="Danh sách loại thiết bị",
            dependencies=[Depends(require_permission(READ))])
def list_equipment_types(
    params: ListParams = Depends(),
    category: Optional[EquipmentGroup] = None,
    code: Optional[str] = None,
    db: Session = Depends(get_db),
):
    return params.run(EquipmentTypeService, db, category=category, code=code)


add_crud_routes(router, EquipmentTypeService, read=READ, write=WRITE,
                out=EquipmentTypeOut, create=EquipmentTypeCreate,
                update=EquipmentTypeUpdate)