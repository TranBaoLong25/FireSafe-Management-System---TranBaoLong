from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.auth import Actor, require_permission
from app.database import get_db
from app.permissions import DOSSIER_DELETE, DOSSIER_READ, DOSSIER_RESTORE, DOSSIER_WRITE
from app.schemas.common import DossierStatus, Page
from app.schemas.details import FireSafetyDossierDetail
from app.schemas.fire_safety_dossier import (
    FireSafetyDossierCreate, FireSafetyDossierOut, FireSafetyDossierUpdate,
)
from app.services import FireSafetyDossierService

from .common import ListParams, add_crud_routes, trash_mode

READ, WRITE, DELETE = DOSSIER_READ, DOSSIER_WRITE, DOSSIER_DELETE
RESTORE = DOSSIER_RESTORE
router = APIRouter(prefix="/dossiers", tags=["Hồ sơ PCCC"])


@router.get("", response_model=Page[FireSafetyDossierOut], summary="Danh sách hồ sơ PCCC")
def list_dossiers(
    params: ListParams = Depends(),
    facility_id: Optional[int] = None,
    status: Optional[DossierStatus] = None,
    db: Session = Depends(get_db),
    only_deleted: bool = Query(False, description="true: xem thùng rác (cần quyền khôi phục)"),
    actor: Actor = Depends(require_permission(READ)),
):
    return params.run(FireSafetyDossierService, db, actor=actor, trash=trash_mode(only_deleted, actor, RESTORE), facility_id=facility_id, status=status)


add_crud_routes(router, FireSafetyDossierService, read=READ, write=WRITE, delete=DELETE, restore=RESTORE,
                out=FireSafetyDossierOut, create=FireSafetyDossierCreate,
                update=FireSafetyDossierUpdate, detail=FireSafetyDossierDetail)
