from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.common import Page
from app.schemas.organization import (
    OrganizationCreate, OrganizationOut, OrganizationUpdate,
)
from app.services import OrganizationService

from .common import ListParams, add_crud_routes

READ, WRITE = "facility:read", "facility:write"
router = APIRouter(prefix="/organizations", tags=["Tổ chức / chủ cơ sở"])


@router.get("", response_model=Page[OrganizationOut], summary="Danh sách tổ chức",
            dependencies=[Depends(require_permission(READ))])
def list_organizations(
    params: ListParams = Depends(),
    db: Session = Depends(get_db),
):
    return params.run(OrganizationService, db)


add_crud_routes(router, OrganizationService, read=READ, write=WRITE,
                out=OrganizationOut, create=OrganizationCreate,
                update=OrganizationUpdate)
