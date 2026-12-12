from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import Actor, require_permission
from app.database import get_db
from app.permissions import FACILITY_DELETE, FACILITY_READ, FACILITY_WRITE
from app.schemas.common import Page
from app.schemas.organization import (
    OrganizationCreate, OrganizationOut, OrganizationUpdate,
)
from app.services import OrganizationService

from .common import ListParams, add_crud_routes

READ, WRITE, DELETE = FACILITY_READ, FACILITY_WRITE, FACILITY_DELETE
router = APIRouter(prefix="/organizations", tags=["Tổ chức / chủ cơ sở"])


@router.get("", response_model=Page[OrganizationOut], summary="Danh sách tổ chức")
def list_organizations(
    params: ListParams = Depends(),
    db: Session = Depends(get_db),
    actor: Actor = Depends(require_permission(READ)),
):
    return params.run(OrganizationService, db, actor=actor)


add_crud_routes(router, OrganizationService, read=READ, write=WRITE, delete=DELETE,
                out=OrganizationOut, create=OrganizationCreate,
                update=OrganizationUpdate)
