from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import Actor, require_permission
from app.database import get_db
from app.permissions import DOSSIER_DELETE, DOSSIER_READ, DOSSIER_WRITE
from app.schemas.common import Page
from app.schemas.document_type import (
    DocumentTypeCreate, DocumentTypeOut, DocumentTypeUpdate,
)
from app.services import DocumentTypeService

from .common import ListParams, add_crud_routes

READ, WRITE, DELETE = DOSSIER_READ, DOSSIER_WRITE, DOSSIER_DELETE
router = APIRouter(prefix="/document-types", tags=["Loại tài liệu"])


@router.get("", response_model=Page[DocumentTypeOut], summary="Danh sách loại tài liệu")
def list_document_types(
    params: ListParams = Depends(),
    is_required: Optional[bool] = None,
    has_expiry: Optional[bool] = None,
    db: Session = Depends(get_db),
    actor: Actor = Depends(require_permission(READ)),
):
    return params.run(DocumentTypeService, db, actor=actor, is_required=is_required, has_expiry=has_expiry)


add_crud_routes(router, DocumentTypeService, read=READ, write=WRITE, delete=DELETE,
                out=DocumentTypeOut, create=DocumentTypeCreate,
                update=DocumentTypeUpdate)
