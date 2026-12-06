from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.common import DocumentStatus, Envelope, Page
from app.schemas.details import DocumentDetail
from app.schemas.document import (
    DocumentCreate, DocumentOut, DocumentUpdate, DocumentUpload,
)
from app.services import DocumentService

from .common import ListParams, add_crud_routes

READ, WRITE = "facility:read", "facility:write"
router = APIRouter(prefix="/documents", tags=["Tài liệu PCCC"])


@router.get("", response_model=Page[DocumentOut], summary="Danh sách tài liệu",
            dependencies=[Depends(require_permission(READ))])
def list_documents(
    params: ListParams = Depends(),
    dossier_id: Optional[int] = None,
    document_type_id: Optional[int] = None,
    status: Optional[DocumentStatus] = None,
    issuing_authority: Optional[str] = None,
    uploaded_by: Optional[int] = None,
    expiry_date_from: Optional[date] = None,
    expiry_date_to: Optional[date] = None,
    db: Session = Depends(get_db),
):
    return params.run(
        DocumentService,
        db,
        dossier_id=dossier_id,
        document_type_id=document_type_id,
        status=status,
        issuing_authority=issuing_authority,
        uploaded_by=uploaded_by,
        expiry_date_from=expiry_date_from,
        expiry_date_to=expiry_date_to,
    )


@router.post("/{item_id}/versions", status_code=201, response_model=Envelope[DocumentDetail],
             summary="Tải file phiên bản mới của tài liệu",
             dependencies=[Depends(require_permission(WRITE))])
def upload_new_version(item_id: int, body: DocumentUpload, db: Session = Depends(get_db)):
    return {"data": DocumentService.upload_new_version(db, item_id, body.model_dump())}


add_crud_routes(router, DocumentService, read=READ, write=WRITE,
                out=DocumentOut, create=DocumentCreate,
                update=DocumentUpdate, detail=DocumentDetail)
