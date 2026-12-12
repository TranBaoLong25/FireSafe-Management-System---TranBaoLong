from app.errors import ConflictError, ValidationError
from app.models import Document, DocumentVersion

from . import access
from .base_service import BaseService


class DocumentVersionService(BaseService):
    """CRUD lịch sử phiên bản tài liệu (dữ liệu lưu vết).

    - Sau khi tạo chỉ sửa được change_note (schema đã loại các trường còn lại).
    - Không tạo phiên bản có số lớn hơn phiên bản hiện tại của tài liệu
      (phiên bản mới phải tạo bằng POST /documents/{id}/versions).
    - Không xóa được phiên bản đang là phiên bản hiện tại.
    """
    model = DocumentVersion
    audit_entity = "document_version"
    parent_checks = {"document_id": access.can_access_document}
    filter_fields = ("document_id", "version_no", "uploaded_by")
    search_fields = ("change_note",)
    default_sort = ["document_id", "version_no"]

    @classmethod
    def access_conditions(cls, actor, trash=False):
        return access.version_conditions(actor)

    @classmethod
    def facility_id_of(cls, db, obj):
        return access.facility_of_document(db, obj.document_id)

    @classmethod
    def validate(cls, db, merged, instance=None):
        if instance is not None:
            return
        document_id, version_no = merged["document_id"], merged["version_no"]

        if db.query(DocumentVersion).filter_by(
            document_id=document_id, version_no=version_no
        ).first():
            raise ConflictError(f"Tài liệu id={document_id} đã có phiên bản {version_no}")

        document = db.get(Document, document_id)
        if version_no > document.version:
            raise ValidationError(
                "Dữ liệu không hợp lệ",
                {"version_no": f"Không được lớn hơn phiên bản hiện tại ({document.version}); "
                               "hãy dùng API tải phiên bản mới"},
            )

    @classmethod
    def before_delete(cls, db, obj):
        if obj.version_no == obj.document.version:
            raise ConflictError("Không thể xóa phiên bản hiện tại của tài liệu")
