from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import Actor, require_permission
from app.database import get_db
from app.permissions import DOSSIER_DELETE, DOSSIER_READ, DOSSIER_WRITE
from app.schemas.common import Page, PlanType
from app.schemas.fire_fighting_plan import (
    FireFightingPlanCreate, FireFightingPlanOut, FireFightingPlanUpdate,
)
from app.services import FireFightingPlanService

from .common import ListParams, add_crud_routes

READ, WRITE, DELETE = DOSSIER_READ, DOSSIER_WRITE, DOSSIER_DELETE
router = APIRouter(prefix="/fire-fighting-plans", tags=["Phương án chữa cháy"])


@router.get("", response_model=Page[FireFightingPlanOut], summary="Danh sách phương án chữa cháy")
def list_fire_fighting_plans(
    params: ListParams = Depends(),
    facility_id: Optional[int] = None,
    plan_type: Optional[PlanType] = None,
    document_id: Optional[int] = None,
    approved_by: Optional[int] = None,
    db: Session = Depends(get_db),
    actor: Actor = Depends(require_permission(READ)),
):
    return params.run(FireFightingPlanService, db, actor=actor,
        facility_id=facility_id,
        plan_type=plan_type,
        document_id=document_id,
        approved_by=approved_by,
    )


add_crud_routes(router, FireFightingPlanService, read=READ, write=WRITE, delete=DELETE,
                out=FireFightingPlanOut, create=FireFightingPlanCreate,
                update=FireFightingPlanUpdate)
