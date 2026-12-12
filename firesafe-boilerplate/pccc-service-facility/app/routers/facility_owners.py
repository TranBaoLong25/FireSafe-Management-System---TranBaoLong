from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import Actor, require_permission
from app.database import get_db
from app.permissions import FACILITY_DELETE, FACILITY_READ, FACILITY_WRITE
from app.schemas.common import OwnerRole, Page
from app.schemas.facility_owner import (
    FacilityOwnerCreate, FacilityOwnerOut, FacilityOwnerUpdate,
)
from app.services import FacilityOwnerService

from .common import ListParams, add_crud_routes

READ, WRITE, DELETE = FACILITY_READ, FACILITY_WRITE, FACILITY_DELETE
router = APIRouter(prefix="/facility-owners", tags=["Chủ sở hữu cơ sở"])


@router.get("", response_model=Page[FacilityOwnerOut], summary="Danh sách liên kết chủ sở hữu")
def list_facility_owners(
    params: ListParams = Depends(),
    facility_id: Optional[int] = None,
    organization_id: Optional[int] = None,
    owner_user_id: Optional[int] = None,
    role: Optional[OwnerRole] = None,
    db: Session = Depends(get_db),
    actor: Actor = Depends(require_permission(READ)),
):
    return params.run(FacilityOwnerService, db, actor=actor,
        facility_id=facility_id,
        organization_id=organization_id,
        owner_user_id=owner_user_id,
        role=role,
    )


add_crud_routes(router, FacilityOwnerService, read=READ, write=WRITE, delete=DELETE,
                out=FacilityOwnerOut, create=FacilityOwnerCreate,
                update=FacilityOwnerUpdate)
