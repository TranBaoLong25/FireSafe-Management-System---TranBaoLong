from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.common import Page, RiskLevel
from app.schemas.facility_type import (
    FacilityTypeCreate, FacilityTypeOut, FacilityTypeUpdate,
)
from app.services import FacilityTypeService

from .common import ListParams, add_crud_routes

READ, WRITE = "facility:read", "facility:write"
router = APIRouter(prefix="/facility-types", tags=["Loại hình cơ sở"])


@router.get("", response_model=Page[FacilityTypeOut], summary="Danh sách loại hình cơ sở",
            dependencies=[Depends(require_permission(READ))])
def list_facility_types(
    params: ListParams = Depends(),
    group_name: Optional[str] = None,
    default_risk_level: Optional[RiskLevel] = None,
    db: Session = Depends(get_db),
):
    return params.run(FacilityTypeService, db, group_name=group_name, default_risk_level=default_risk_level)


add_crud_routes(router, FacilityTypeService, read=READ, write=WRITE,
                out=FacilityTypeOut, create=FacilityTypeCreate,
                update=FacilityTypeUpdate)
