from datetime import datetime, timezone

from sqlalchemy import func

from app.errors import ValidationError
from app.models import Document, DocumentType, DocumentVersion

from .base_service import BaseService


class DocumentService(BaseService):
    """CRUD tài liệu PCCC, kèm quản lý phiên bản.

    - Tạo tài liệu có file_url: version = 1 và tự ghi phiên bản 1 vào lịch sử.
    - Thông tin file hiện tại (file_url, file_name, file_size, mime_type, uploaded_by)
      và `version` KHÔNG sửa được bằng update (schema đã loại); muốn thay file phải
      gọi `upload_new_version` để mọi lần đổi file đều có lịch sử.
    - Không xóa được tài liệu đang được phương án chữa cháy đính kèm.
    """
    model = Document
    filter_fields = ("dossier_id", "document_type_id", "status", "issuing_authority", "uploaded_by")
    range_fields = ("expiry_date",)   # ?expiry_date_to=2026-12-31: hết hạn trước/đúng ngày
    search_fields = ("title", "document_no", "file_name")
    detail_relations = ("versions",)

    @classmethod
    def validate(cls, db, merged, instance=None):
        issue, expiry = merged.get("issue_date"), merged.get("expiry_date")
        if issue and expiry and expiry < issue:
            raise ValidationError("Dữ liệu không hợp lệ", {"expiry_date": "Không được trước issue_date"})

        # Loại tài liệu có thời hạn thì bắt buộc có ngày hết hạn
        # (chỉ kiểm tra khi tạo mới hoặc khi đổi các trường liên quan)
        touched = (
            instance is None
            or expiry != instance.expiry_date
            or merged["document_type_id"] != instance.document_type_id
        )
        if touched:
            doc_type = db.get(DocumentType, merged["document_type_id"])
            if doc_type and doc_type.has_expiry and not expiry:
                raise ValidationError(
                    "Dữ liệu không hợp lệ",
                    {"expiry_date": f"Loại tài liệu '{doc_type.name}' có thời hạn, cần nhập ngày hết hạn"},
                )

    @classmethod
    def before_save(cls, db, obj, is_new):
        if is_new:
            obj.version = 1
            if obj.file_url:
                obj.versions.append(DocumentVersion(
                    version_no=1, file_url=obj.file_url,
                    uploaded_by=obj.uploaded_by, change_note="Tải lên lần đầu",
                ))

    @classmethod
    def before_delete(cls, db, obj):
        cls.ensure_no_related(obj, "fire_fighting_plans", "phương án chữa cháy đính kèm")

    @classmethod
    def upload_new_version(cls, db, pk: int, data: dict):
        """Tải file phiên bản mới: thêm một dòng vào lịch sử (số = lớn nhất + 1) và
        cập nhật version + thông tin file hiện tại. Trả về tài liệu (kèm lịch sử)."""
        document = cls._get_or_404(db, pk)
        new_no = (
            db.query(func.max(DocumentVersion.version_no))
            .filter(DocumentVersion.document_id == pk).scalar() or 0
        ) + 1

        document.versions.append(DocumentVersion(
            version_no=new_no, file_url=data["file_url"],
            uploaded_by=data.get("uploaded_by"), change_note=data.get("change_note"),
        ))
        document.version = new_no
        for key in ("file_url", "file_name", "file_size", "mime_type", "uploaded_by"):
            setattr(document, key, data.get(key))
        document.uploaded_at = datetime.now(timezone.utc).replace(tzinfo=None)

        cls._commit(db)
        return cls.get_by_id(db, pk)
