from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.common import FacilityStatus, Page, RiskLevel
from app.schemas.details import FacilityDetail
from app.schemas.facility import (
    FacilityCreate, FacilityOut, FacilityUpdate,
)
from app.services import FacilityService

from .common import ListParams, add_crud_routes

READ, WRITE = "facility:read", "facility:write"
router = APIRouter(prefix="/facilities", tags=["Cơ sở"])


@router.get("", response_model=Page[FacilityOut], summary="Danh sách cơ sở",
            dependencies=[Depends(require_permission(READ))])
def list_facilities(
    params: ListParams = Depends(),
    facility_type_id: Optional[int] = None,
    management_unit_id: Optional[int] = None,
    risk_level: Optional[RiskLevel] = None,
    is_fire_safety_managed: Optional[bool] = None,
    province_code: Optional[str] = None,
    district_code: Optional[str] = None,
    ward_code: Optional[str] = None,
    status: Optional[FacilityStatus] = None,
    db: Session = Depends(get_db),
):
    return params.run(
        FacilityService,
        db,
        facility_type_id=facility_type_id,
        management_unit_id=management_unit_id,
        risk_level=risk_level,
        is_fire_safety_managed=is_fire_safety_managed,
        province_code=province_code,
        district_code=district_code,
        ward_code=ward_code,
        status=status,
    )


add_crud_routes(router, FacilityService, read=READ, write=WRITE,
                out=FacilityOut, create=FacilityCreate,
                update=FacilityUpdate, detail=FacilityDetail)
