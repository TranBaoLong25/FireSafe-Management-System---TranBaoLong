from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.common import Page
from app.schemas.equipment_certificate import (
    EquipmentCertificateCreate, EquipmentCertificateOut, EquipmentCertificateUpdate,
)
from app.services import EquipmentCertificateService

from .common import ListParams, add_crud_routes

READ, WRITE = "equipment:read", "equipment:write"
router = APIRouter(prefix="/equipment-certificates", tags=["Giấy kiểm định"])


@router.get("", response_model=Page[EquipmentCertificateOut],
            summary="Danh sách giấy kiểm định",
            dependencies=[Depends(require_permission(READ))])
def list_equipment_certificates(
    params: ListParams = Depends(),
    equipment_id: Optional[int] = None,
    certificate_no: Optional[str] = None,
    expiry_date_from: Optional[date] = None,
    expiry_date_to: Optional[date] = None,
    db: Session = Depends(get_db),
):
    return params.run(EquipmentCertificateService, db, equipment_id=equipment_id,
                      certificate_no=certificate_no, expiry_date_from=expiry_date_from,
                      expiry_date_to=expiry_date_to)


add_crud_routes(router, EquipmentCertificateService, read=READ, write=WRITE,
                out=EquipmentCertificateOut, create=EquipmentCertificateCreate,
                update=EquipmentCertificateUpdate)