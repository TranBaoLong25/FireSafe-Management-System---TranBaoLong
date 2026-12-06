from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.common import InspectionKind, Page
from app.schemas.details import InspectionTemplateDetail
from app.schemas.inspection_template import (
    InspectionTemplateCreate, InspectionTemplateOut, InspectionTemplateUpdate,
)
from app.services import InspectionTemplateService

from .common import ListParams, add_crud_routes

READ, WRITE = "checklist:read", "checklist:write"
router = APIRouter(prefix="/inspection-templates", tags=["Mẫu kiểm tra"])


@router.get("", response_model=Page[InspectionTemplateOut], summary="Danh sách mẫu kiểm tra",
            dependencies=[Depends(require_permission(READ))])
def list_templates(
    params: ListParams = Depends(),
    inspection_kind: Optional[InspectionKind] = None,
    facility_type_id: Optional[int] = None,
    is_active: Optional[bool] = None,
    code: Optional[str] = None,
    version: Optional[int] = None,
    db: Session = Depends(get_db),
):
    return params.run(InspectionTemplateService, db, inspection_kind=inspection_kind,
                      facility_type_id=facility_type_id, is_active=is_active,
                      code=code, version=version)


add_crud_routes(router, InspectionTemplateService, read=READ, write=WRITE,
                out=InspectionTemplateOut, create=InspectionTemplateCreate,
                update=InspectionTemplateUpdate, detail=InspectionTemplateDetail)
