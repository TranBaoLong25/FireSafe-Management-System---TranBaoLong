from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.common import ItemResult, Page
from app.schemas.inspection_result_item import (
    InspectionResultItemCreate, InspectionResultItemOut, InspectionResultItemUpdate,
)
from app.services import InspectionResultItemService

from .common import ListParams, add_crud_routes

READ, WRITE = "finding:read", "finding:write"
router = APIRouter(prefix="/inspection-result-items", tags=["Kết quả tiêu chí"])


@router.get("", response_model=Page[InspectionResultItemOut],
            summary="Danh sách kết quả tiêu chí",
            dependencies=[Depends(require_permission(READ))])
def list_result_items(
    params: ListParams = Depends(),
    inspection_id: Optional[int] = None,
    template_item_id: Optional[int] = None,
    result: Optional[ItemResult] = None,
    db: Session = Depends(get_db),
):
    return params.run(InspectionResultItemService, db, inspection_id=inspection_id,
                      template_item_id=template_item_id, result=result)


add_crud_routes(router, InspectionResultItemService, read=READ, write=WRITE,
                out=InspectionResultItemOut, create=InspectionResultItemCreate,
                update=InspectionResultItemUpdate)
