from datetime import date, datetime
from typing import Optional

from .common import DocumentStatus, Strict, Str100, Str255, Str500, partial


class DocumentCreate(Strict):
    dossier_id: int
    document_type_id: int
    title: Str255
    document_no: Optional[Str100] = None
    issue_date: Optional[date] = None
    expiry_date: Optional[date] = None
    issuing_authority: Optional[Str255] = None
    # Thông tin file lần đầu (nếu có file_url thì tự ghi phiên bản 1 vào lịch sử)
    file_url: Optional[Str500] = None
    file_name: Optional[Str255] = None
    file_size: Optional[int] = None
    mime_type: Optional[Str100] = None
    status: Optional[DocumentStatus] = "valid"
    uploaded_by: Optional[int] = None


# Không đổi hồ sơ; thông tin file chỉ đổi qua POST /documents/{id}/versions
DocumentUpdate = partial(
    DocumentCreate, "DocumentUpdate",
    exclude=("dossier_id", "file_url", "file_name", "file_size", "mime_type", "uploaded_by"),
)


class DocumentUpload(Strict):
    """Body của POST /documents/{id}/versions (tải file phiên bản mới)."""
    file_url: Str500
    file_name: Optional[Str255] = None
    file_size: Optional[int] = None
    mime_type: Optional[Str100] = None
    uploaded_by: Optional[int] = None
    change_note: Optional[str] = None


class DocumentOut(DocumentCreate):
    model_config = {"extra": "ignore"}
    document_id: int
    version: int
    uploaded_at: datetime
    deleted_at: Optional[datetime] = None
    deleted_by: Optional[int] = None
