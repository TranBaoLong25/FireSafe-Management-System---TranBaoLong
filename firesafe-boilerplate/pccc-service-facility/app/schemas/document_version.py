from datetime import datetime
from typing import Annotated, Optional

from pydantic import Field

from .common import Strict, Str500, partial


class DocumentVersionCreate(Strict):
    document_id: int
    version_no: Annotated[int, Field(ge=1)]
    file_url: Str500
    uploaded_by: Optional[int] = None
    change_note: Optional[str] = None


# Là dữ liệu lưu vết: sau khi tạo chỉ sửa được change_note
DocumentVersionUpdate = partial(
    DocumentVersionCreate, "DocumentVersionUpdate",
    exclude=("document_id", "version_no", "file_url", "uploaded_by"),
)


class DocumentVersionOut(DocumentVersionCreate):
    model_config = {"extra": "ignore"}
    document_version_id: int
    uploaded_at: datetime
    file_name: Optional[str] = None
    file_size: Optional[int] = None
    mime_type: Optional[str] = None
