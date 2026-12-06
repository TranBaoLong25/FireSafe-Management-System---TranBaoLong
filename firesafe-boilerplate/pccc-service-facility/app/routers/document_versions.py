from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.common import Page
from app.schemas.document_version import (
    DocumentVersionCreate, DocumentVersionOut, DocumentVersionUpdate,
)
from app.services import DocumentVersionService

from .common import ListParams, add_crud_routes

READ, WRITE = "facility:read", "facility:write"
router = APIRouter(prefix="/document-versions", tags=["Phiên bản tài liệu"])


@router.get("", response_model=Page[DocumentVersionOut], summary="Danh sách phiên bản tài liệu",
            dependencies=[Depends(require_permission(READ))])
def list_document_versions(
    params: ListParams = Depends(),
    document_id: Optional[int] = None,
    version_no: Optional[int] = None,
    uploaded_by: Optional[int] = None,
    db: Session = Depends(get_db),
):
    return params.run(
        DocumentVersionService,
        db,
        document_id=document_id,
        version_no=version_no,
        uploaded_by=uploaded_by,
    )


add_crud_routes(router, DocumentVersionService, read=READ, write=WRITE,
                out=DocumentVersionOut, create=DocumentVersionCreate,
                update=DocumentVersionUpdate)
