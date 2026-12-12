from app.errors import InvalidTransitionError, LockedError, ValidationError
from app.models import Inspection, InspectionTemplate, InspectionTemplateItem, SelfInspection

from . import notifier
from .base_service import BaseService, utcnow
from .inspection_service import apply_parent_filters


class SelfInspectionService(BaseService):
    """CRUD phiếu tự kiểm tra (UC05) và hai hành động của luồng nộp, tiếp nhận.

    Luồng:  DRAFT --submit (cơ sở)--> SUBMITTED --receive (Công an)--> RECEIVED
    Tạo phiếu: trước hết tạo bản ghi cha ở `inspections` (inspection_kind = SELF),
    sau đó truyền `inspection_id` đó vào đây.
    """
    model = SelfInspection
    filter_fields = ("template_id", "inspector_user_id", "period")
    search_fields = ("code", "period", "note")
    detail_relations = ("inspection",)

    @classmethod
    def _base_query(cls, db, filters):
        query = db.query(SelfInspection).join(
            Inspection, Inspection.inspection_id == SelfInspection.inspection_id
        )
        return apply_parent_filters(query, filters)

    @classmethod
    def validate(cls, db, merged, instance=None):
        parent = db.get(Inspection, merged["inspection_id"])
        if instance is None:
            if parent.inspection_kind != "SELF":
                raise ValidationError(
                    "Dữ liệu không hợp lệ",
                    {"inspection_id": "Bản ghi cha phải có inspection_kind = SELF"},
                )
        elif parent.status != "DRAFT":
            raise LockedError("Phiếu đã gửi, không được sửa")

        template = db.get(InspectionTemplate, merged["template_id"])
        if template.inspection_kind != "SELF":
            raise ValidationError(
                "Dữ liệu không hợp lệ",
                {"template_id": "Phải dùng mẫu có inspection_kind = SELF"},
            )

    @classmethod
    def before_delete(cls, db, obj):
        if obj.inspection.status != "DRAFT":
            raise LockedError("Phiếu đã gửi, không được xóa")

    @classmethod
    def submit(cls, db, pk: int):
        """Cơ sở nộp phiếu: DRAFT -> SUBMITTED, khóa phiếu và báo cho Manager."""
        obj = cls._get_or_404(db, pk)
        parent = obj.inspection
        if parent.status != "DRAFT":
            raise LockedError("Phiếu đã được gửi trước đó")

        template_items = (
            db.query(InspectionTemplateItem)
            .filter(InspectionTemplateItem.template_id == obj.template_id)
            .all()
        )
        if not template_items:
            raise ValidationError("Mẫu kiểm tra chưa có tiêu chí nào, không thể gửi phiếu")

        answered = {r.template_item_id for r in parent.result_items}
        missing = sorted(i.template_item_id for i in template_items if i.template_item_id not in answered)
        if missing:
            raise ValidationError(
                "Chưa trả lời hết các tiêu chí", {"missing_template_item_ids": missing}
            )

        parent.status = "SUBMITTED"
        obj.submitted_at = utcnow()
        cls._commit(db)

        # Thông báo sau khi đã lưu; lỗi thông báo không làm mất việc gửi phiếu
        notifier.notify_managers(
            notifier.SELF_INSPECTION_SUBMITTED,
            {
                "self_inspection_id": obj.inspection_id,
                "code": obj.code,
                "facility_id": parent.facility_id,
                "submitted_at": obj.submitted_at.isoformat(),
            },
        )
        return cls.get_by_id(db, pk)

    @classmethod
    def receive(cls, db, pk: int, actor_id=None):
        """Công an tiếp nhận phiếu: SUBMITTED -> RECEIVED, ghi người và thời điểm tiếp nhận."""
        obj = cls._get_or_404(db, pk)
        parent = obj.inspection
        if parent.status != "SUBMITTED":
            raise InvalidTransitionError(
                f"Chỉ tiếp nhận phiếu đang SUBMITTED, phiếu này đang {parent.status}",
                {"status": parent.status},
            )

        parent.status = "RECEIVED"
        obj.received_by = actor_id
        obj.received_at = utcnow()
        cls._commit(db)

        notifier.notify_roles(
            notifier.SELF_INSPECTION_RECEIVED,
            ["FACILITY_OWNER"],
            {
                "self_inspection_id": obj.inspection_id,
                "code": obj.code,
                "facility_id": parent.facility_id,
                "received_at": obj.received_at.isoformat(),
            },
        )
        return cls.get_by_id(db, pk)
