from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.common import Page, WaterSourceStatus, WaterSourceType
from app.schemas.water_source import WaterSourceCreate, WaterSourceOut, WaterSourceUpdate
from app.services import WaterSourceService

from .common import ListParams, add_crud_routes

READ, WRITE = "safety:read", "safety:write"
router = APIRouter(prefix="/water-sources", tags=["Nguồn nước chữa cháy"])


@router.get("", response_model=Page[WaterSourceOut], summary="Danh sách nguồn nước chữa cháy",
            dependencies=[Depends(require_permission(READ))])
def list_water_sources(
    params: ListParams = Depends(),
    facility_id: Optional[int] = None,
    is_public: Optional[bool] = None,
    source_type: Optional[WaterSourceType] = None,
    status: Optional[WaterSourceStatus] = None,
    db: Session = Depends(get_db),
):
    return params.run(WaterSourceService, db, facility_id=facility_id, is_public=is_public,
                      source_type=source_type, status=status)


add_crud_routes(router, WaterSourceService, read=READ, write=WRITE,
                out=WaterSourceOut, create=WaterSourceCreate, update=WaterSourceUpdate)