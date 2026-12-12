from app.errors import LockedError, ValidationError
from app.models import Inspection, InspectionResultItem, InspectionTemplateItem

from .base_service import BaseService


class InspectionResultItemService(BaseService):
    """CRUD kết quả từng tiêu chí.

    Cuộc kiểm tra của Công an: chỉ tạo, sửa, xóa kết quả khi cuộc kiểm tra đang IN_PROGRESS.

    Quy tắc cho phiếu TỰ KIỂM TRA:
    - Tiêu chí KHÔNG ĐẠT (FAIL): bắt buộc `finding` (ghi chú) và `remediation_deadline`.
    - Tiêu chí có `require_evidence`: bắt buộc `evidence_urls` không rỗng
      (trừ khi chọn NOT_APPLICABLE).
    - Phiếu đã gửi (status != DRAFT): không tạo/sửa/xóa kết quả.
    """
    model = InspectionResultItem
    filter_fields = ("inspection_id", "template_item_id", "result")
    search_fields = ("finding", "recommendation", "answer_value")

    @classmethod
    def validate(cls, db, merged, instance=None):
        inspection = db.get(Inspection, merged["inspection_id"])
        item = db.get(InspectionTemplateItem, merged["template_item_id"])
        is_self = inspection.inspection_kind == "SELF"

        if is_self and inspection.status != "DRAFT":
            raise LockedError("Phiếu đã gửi, không được sửa kết quả")
        if not is_self and inspection.status != "IN_PROGRESS":
            raise LockedError("Chỉ ghi kết quả khi cuộc kiểm tra đang diễn ra")

        # Phiếu tự kiểm tra: tiêu chí phải thuộc đúng mẫu của phiếu
        if is_self and inspection.self_inspection:
            if inspection.self_inspection.template_id != item.template_id:
                raise ValidationError(
                    "Dữ liệu không hợp lệ",
                    {"template_item_id": "Tiêu chí không thuộc mẫu của phiếu tự kiểm tra"},
                )

        # Cuộc kiểm tra Công an: tiêu chí phải thuộc mẫu của cuộc kiểm tra (nếu có chọn mẫu)
        if not is_self and inspection.official_inspection:
            template_id = inspection.official_inspection.template_id
            if template_id is not None and template_id != item.template_id:
                raise ValidationError(
                    "Dữ liệu không hợp lệ",
                    {"template_item_id": "Tiêu chí không thuộc mẫu của cuộc kiểm tra"},
                )

        errors = {}
        value = merged.get("answer_value")
        if item.answer_type == "NUMBER" and value not in (None, ""):
            try:
                float(value)
            except (TypeError, ValueError):
                errors["answer_value"] = "Tiêu chí này yêu cầu giá trị số"

        if is_self:
            result = merged.get("result")
            if result == "FAIL":
                if not (merged.get("finding") or "").strip():
                    errors["finding"] = "Bắt buộc ghi chú khi tiêu chí không đạt"
                if merged.get("remediation_deadline") is None:
                    errors["remediation_deadline"] = (
                        "Bắt buộc có thời hạn khắc phục khi tiêu chí không đạt"
                    )
            if item.require_evidence and result != "NOT_APPLICABLE":
                evidence = merged.get("evidence_urls")
                has_evidence = isinstance(evidence, list) and any(
                    isinstance(e, str) and e.strip() for e in evidence
                )
                if not has_evidence:
                    errors["evidence_urls"] = "Tiêu chí này bắt buộc có ảnh/tài liệu minh chứng"

        if errors:
            raise ValidationError("Dữ liệu không hợp lệ", errors)

    @classmethod
    def before_delete(cls, db, obj):
        inspection = obj.inspection
        if inspection.inspection_kind == "SELF" and inspection.status != "DRAFT":
            raise LockedError("Phiếu đã gửi, không được xóa kết quả")
        if inspection.inspection_kind == "OFFICIAL" and inspection.status != "IN_PROGRESS":
            raise LockedError("Chỉ xóa kết quả khi cuộc kiểm tra đang diễn ra")
