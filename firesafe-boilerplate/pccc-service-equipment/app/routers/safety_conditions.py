from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.common import Page
from app.schemas.safety_condition import (
    SafetyConditionCreate, SafetyConditionOut, SafetyConditionUpdate,
)
from app.services import SafetyConditionService

from .common import ListParams, add_crud_routes

READ, WRITE = "safety:read", "safety:write"
router = APIRouter(prefix="/safety-conditions", tags=["Điều kiện an toàn PCCC"])


@router.get("", response_model=Page[SafetyConditionOut],
            summary="Danh sách điều kiện an toàn PCCC",
            dependencies=[Depends(require_permission(READ))])
def list_safety_conditions(
    params: ListParams = Depends(),
    category: Optional[str] = None,
    code: Optional[str] = None,
    db: Session = Depends(get_db),
):
    return params.run(SafetyConditionService, db, category=category, code=code)


add_crud_routes(router, SafetyConditionService, read=READ, write=WRITE,
                out=SafetyConditionOut, create=SafetyConditionCreate,
                update=SafetyConditionUpdate)