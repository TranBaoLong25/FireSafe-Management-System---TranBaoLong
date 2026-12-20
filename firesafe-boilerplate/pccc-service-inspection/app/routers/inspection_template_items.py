from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.common import AnswerType, Page
from app.schemas.inspection_template_item import (
    InspectionTemplateItemCreate, InspectionTemplateItemOut, InspectionTemplateItemUpdate,
)
from app.services import InspectionTemplateItemService

from .common import ListParams, add_crud_routes

READ, WRITE = "checklist:read", "checklist:write"
router = APIRouter(prefix="/inspection-template-items", tags=["Tiêu chí mẫu kiểm tra"])


@router.get("", response_model=Page[InspectionTemplateItemOut], summary="Danh sách tiêu chí",
            dependencies=[Depends(require_permission(READ))])
def list_template_items(
    params: ListParams = Depends(),
    template_id: Optional[int] = None,
    item_code: Optional[str] = None,
    group_name: Optional[str] = None,
    is_critical: Optional[bool] = None,
    answer_type: Optional[AnswerType] = None,
    db: Session = Depends(get_db),
):
    return params.run(InspectionTemplateItemService, db, template_id=template_id,
                      item_code=item_code, group_name=group_name, is_critical=is_critical, answer_type=answer_type)


add_crud_routes(router, InspectionTemplateItemService, read=READ, write=WRITE,
                out=InspectionTemplateItemOut, create=InspectionTemplateItemCreate,
                update=InspectionTemplateItemUpdate)
