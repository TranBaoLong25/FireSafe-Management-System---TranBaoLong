from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import Actor, require_permission
from app.database import get_db
from app.permissions import FACILITY_DELETE, FACILITY_READ, FACILITY_WRITE
from app.schemas.common import Page
from app.schemas.facility_contact import (
    FacilityContactCreate, FacilityContactOut, FacilityContactUpdate,
)
from app.services import FacilityContactService

from .common import ListParams, add_crud_routes

READ, WRITE, DELETE = FACILITY_READ, FACILITY_WRITE, FACILITY_DELETE
router = APIRouter(prefix="/facility-contacts", tags=["Người liên hệ"])


@router.get("", response_model=Page[FacilityContactOut], summary="Danh sách người liên hệ")
def list_facility_contacts(
    params: ListParams = Depends(),
    facility_id: Optional[int] = None,
    is_primary: Optional[bool] = None,
    db: Session = Depends(get_db),
    actor: Actor = Depends(require_permission(READ)),
):
    return params.run(FacilityContactService, db, actor=actor, facility_id=facility_id, is_primary=is_primary)


add_crud_routes(router, FacilityContactService, read=READ, write=WRITE, delete=DELETE,
                out=FacilityContactOut, create=FacilityContactCreate,
                update=FacilityContactUpdate)
