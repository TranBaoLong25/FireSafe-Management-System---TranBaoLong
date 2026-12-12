from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.auth import Actor, require_permission
from app.database import get_db
from app.permissions import DOSSIER_DELETE, DOSSIER_READ, DOSSIER_RESTORE, DOSSIER_WRITE
from app.services import file_storage
from app.schemas.common import DocumentStatus, Envelope, Page
from app.schemas.details import DocumentDetail
from app.schemas.document import (
    DocumentCreate, DocumentOut, DocumentUpdate, DocumentUpload,
)
from app.services import DocumentService

from .common import ListParams, add_crud_routes, trash_mode

READ, WRITE, DELETE = DOSSIER_READ, DOSSIER_WRITE, DOSSIER_DELETE
RESTORE = DOSSIER_RESTORE
router = APIRouter(prefix="/documents", tags=["Tài liệu PCCC"])


@router.get("", response_model=Page[DocumentOut], summary="Danh sách tài liệu")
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
    only_deleted: bool = Query(False, description="true: xem thùng rác (cần quyền khôi phục)"),
    actor: Actor = Depends(require_permission(READ)),
):
    return params.run(DocumentService, db, actor=actor, trash=trash_mode(only_deleted, actor, RESTORE),
        dossier_id=dossier_id,
        document_type_id=document_type_id,
        status=status,
        issuing_authority=issuing_authority,
        uploaded_by=uploaded_by,
        expiry_date_from=expiry_date_from,
        expiry_date_to=expiry_date_to,
    )


@router.post("/{item_id}/files", status_code=201, response_model=Envelope[DocumentDetail],
             summary="Tải file lên (PDF, PNG, JPG), tạo phiên bản mới")
def upload_file(
    item_id: int,
    file: UploadFile = File(..., description="PDF, PNG hoặc JPG, tối đa MAX_UPLOAD_MB"),
    change_note: Optional[str] = Form(None, description="Ghi chú thay đổi"),
    db: Session = Depends(get_db),
    actor: Actor = Depends(require_permission(WRITE)),
):
    data = file_storage.read_limited(file)
    return {"data": DocumentService.upload_file(
        db, item_id, actor, file.filename or "", data, change_note)}


def _file_response(found):
    path, name, mime = found
    return FileResponse(path, media_type=mime, filename=name,
                        headers={"X-Content-Type-Options": "nosniff"})


@router.get("/{item_id}/file", summary="Tải file của phiên bản hiện tại")
def download_current_file(
    item_id: int, db: Session = Depends(get_db),
    actor: Actor = Depends(require_permission(READ)),
):
    return _file_response(DocumentService.file_of(db, item_id, None, actor))


@router.get("/{item_id}/versions/{version_no}/file", summary="Tải file của một phiên bản")
def download_version_file(
    item_id: int, version_no: int, db: Session = Depends(get_db),
    actor: Actor = Depends(require_permission(READ)),
):
    return _file_response(DocumentService.file_of(db, item_id, version_no, actor))


@router.post("/{item_id}/versions", status_code=201, response_model=Envelope[DocumentDetail],
             summary="Ghi phiên bản mới từ liên kết file ngoài (file_url)")
def upload_new_version(
    item_id: int, body: DocumentUpload, db: Session = Depends(get_db),
    actor: Actor = Depends(require_permission(WRITE)),
):
    return {"data": DocumentService.upload_new_version(db, item_id, body.model_dump(), actor)}


add_crud_routes(router, DocumentService, read=READ, write=WRITE, delete=DELETE, restore=RESTORE,
                out=DocumentOut, create=DocumentCreate,
                update=DocumentUpdate, detail=DocumentDetail)
