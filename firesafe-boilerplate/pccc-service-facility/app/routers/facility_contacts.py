from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.common import Page
from app.schemas.facility_contact import (
    FacilityContactCreate, FacilityContactOut, FacilityContactUpdate,
)
from app.services import FacilityContactService

from .common import ListParams, add_crud_routes

READ, WRITE = "facility:read", "facility:write"
router = APIRouter(prefix="/facility-contacts", tags=["Người liên hệ"])


@router.get("", response_model=Page[FacilityContactOut], summary="Danh sách người liên hệ",
            dependencies=[Depends(require_permission(READ))])
def list_facility_contacts(
    params: ListParams = Depends(),
    facility_id: Optional[int] = None,
    is_primary: Optional[bool] = None,
    db: Session = Depends(get_db),
):
    return params.run(FacilityContactService, db, facility_id=facility_id, is_primary=is_primary)


add_crud_routes(router, FacilityContactService, read=READ, write=WRITE,
                out=FacilityContactOut, create=FacilityContactCreate,
                update=FacilityContactUpdate)
