from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.common import InspectionKind, InspectionStatus, OverallResult, Page
from app.schemas.details import InspectionDetail
from app.schemas.inspection import InspectionCreate, InspectionOut, InspectionUpdate
from app.services import InspectionService

from .common import ListParams, add_crud_routes

READ, WRITE = "inspection:read", "inspection:write"
router = APIRouter(prefix="/inspections", tags=["Kiểm tra (bảng cha)"])


@router.get("", response_model=Page[InspectionOut], summary="Danh sách lần kiểm tra",
            dependencies=[Depends(require_permission(READ))])
def list_inspections(
    params: ListParams = Depends(),
    inspection_kind: Optional[InspectionKind] = None,
    facility_id: Optional[int] = None,
    status: Optional[InspectionStatus] = None,
    overall_result: Optional[OverallResult] = None,
    inspection_date_from: Optional[date] = None,
    inspection_date_to: Optional[date] = None,
    db: Session = Depends(get_db),
):
    return params.run(InspectionService, db, inspection_kind=inspection_kind,
                      facility_id=facility_id, status=status, overall_result=overall_result,
                      inspection_date_from=inspection_date_from,
                      inspection_date_to=inspection_date_to)


add_crud_routes(router, InspectionService, read=READ, write=WRITE,
                out=InspectionOut, create=InspectionCreate, update=InspectionUpdate,
                detail=InspectionDetail)
