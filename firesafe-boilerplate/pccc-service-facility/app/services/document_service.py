from sqlalchemy import func

from app.errors import NotFoundError, ValidationError
from app.models import Document, DocumentType, DocumentVersion

from . import access, file_storage
from .base_service import BaseService, jsonable, utcnow


class DocumentService(BaseService):
    """CRUD tài liệu PCCC, kèm quản lý phiên bản.

    - Tạo tài liệu có file_url: version = 1 và tự ghi phiên bản 1 vào lịch sử.
    - Thông tin file hiện tại (file_url, file_name, file_size, mime_type, uploaded_by)
      và `version` KHÔNG sửa được bằng update (schema đã loại); muốn thay file phải
      gọi `upload_new_version` để mọi lần đổi file đều có lịch sử.
    - Có thể tải file PDF/ảnh lên (`upload_file`) và tải về (`file_of`); mỗi lần tải lên là
      một phiên bản mới, các phiên bản cũ vẫn tải về được.
    - Xóa là xóa mềm (khôi phục được); không xóa được tài liệu đang được phương án
      chữa cháy đính kèm. Mọi thay đổi và lần tải file được ghi nhật ký.
    """
    model = Document
    soft_delete = True
    audit_entity = "document"
    parent_checks = {"dossier_id": access.can_access_dossier}
    filter_fields = ("dossier_id", "document_type_id", "status", "issuing_authority", "uploaded_by")
    range_fields = ("expiry_date",)   # ?expiry_date_to=2026-12-31: hết hạn trước/đúng ngày
    search_fields = ("title", "document_no", "file_name")
    detail_relations = ("versions",)

    @classmethod
    def access_conditions(cls, actor, trash=False):
        return access.document_conditions(actor, trash)

    @classmethod
    def facility_id_of(cls, db, obj):
        return access.facility_of_dossier(db, obj.dossier_id)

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
    def _add_version(cls, db, document, *, file_url, file_name, file_size, mime_type,
                     storage_key, uploaded_by, change_note, actor):
        """Thêm một dòng vào lịch sử (số = lớn nhất + 1), cập nhật version và thông tin
        file hiện tại, ghi nhật ký UPLOAD. Chưa commit."""
        new_no = (
            db.query(func.max(DocumentVersion.version_no))
            .filter(DocumentVersion.document_id == document.document_id).scalar() or 0
        ) + 1

        document.versions.append(DocumentVersion(
            version_no=new_no, file_url=file_url, file_name=file_name, file_size=file_size,
            mime_type=mime_type, storage_key=storage_key,
            uploaded_by=uploaded_by, change_note=change_note,
        ))
        document.version = new_no
        document.file_url = file_url
        document.file_name = file_name
        document.file_size = file_size
        document.mime_type = mime_type
        document.uploaded_by = uploaded_by
        document.uploaded_at = utcnow()

        cls._flush(db)
        cls._audit(db, document.document_id, cls.facility_id_of(db, document), "UPLOAD",
                   {"version_no": new_no, "file_name": jsonable(file_name),
                    "file_size": file_size}, actor)
        return new_no

    @classmethod
    def upload_new_version(cls, db, pk: int, data: dict, actor=None):
        """Ghi phiên bản mới từ một liên kết file ngoài (file_url). Trả về tài liệu kèm lịch sử."""
        document = cls._get_visible(db, pk, actor)
        cls._add_version(
            db, document, file_url=data["file_url"], file_name=data.get("file_name"),
            file_size=data.get("file_size"), mime_type=data.get("mime_type"), storage_key=None,
            uploaded_by=data.get("uploaded_by"), change_note=data.get("change_note"), actor=actor,
        )
        cls._commit(db)
        return cls.get_by_id(db, pk, actor)

    @classmethod
    def upload_file(cls, db, pk: int, actor, filename: str, data: bytes, change_note=None):
        """Nhận file PDF/ảnh, lưu vào kho và tạo phiên bản mới. Trả về tài liệu kèm lịch sử."""
        document = cls._get_visible(db, pk, actor)
        ext, mime = file_storage.detect(filename, data)
        next_no = (
            db.query(func.max(DocumentVersion.version_no))
            .filter(DocumentVersion.document_id == pk).scalar() or 0
        ) + 1
        key = file_storage.save(pk, next_no, ext, data)
        try:
            cls._add_version(
                db, document, file_url=f"/api/v1/documents/{pk}/versions/{next_no}/file",
                file_name=file_storage.clean_name(filename) or f"tai-lieu{ext}",
                file_size=len(data), mime_type=mime, storage_key=key,
                uploaded_by=actor.user_id if actor else None, change_note=change_note,
                actor=actor,
            )
            cls._commit(db)
        except Exception:
            db.rollback()
            file_storage.remove(key)   # không để lại file mồ côi khi ghi CSDL lỗi
            raise
        return cls.get_by_id(db, pk, actor)

    @classmethod
    def file_of(cls, db, pk: int, version_no, actor=None):
        """(đường dẫn, tên file, mime) của một phiên bản; version_no=None là phiên bản hiện tại."""
        document = cls._get_visible(db, pk, actor)
        number = document.version if version_no is None else version_no
        version = next((v for v in document.versions if v.version_no == number), None)
        if version is None:
            raise NotFoundError(f"Tài liệu id={pk} không có phiên bản {number}")
        if not version.storage_key:
            raise NotFoundError("Phiên bản này không có file lưu trong hệ thống (chỉ có liên kết ngoài)")
        path = file_storage.path_of(version.storage_key)
        if not path.is_file():
            raise NotFoundError("Không tìm thấy file trên máy chủ")
        return path, version.file_name or path.name, version.mime_type or "application/octet-stream"
