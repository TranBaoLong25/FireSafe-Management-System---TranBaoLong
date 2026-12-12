from app.errors import InvalidTransitionError, LockedError, ValidationError
from app.models import InspectionPlan

from . import notifier
from .base_service import BaseService, utcnow


class InspectionPlanService(BaseService):
    """CRUD kế hoạch kiểm tra và các hành động trình, duyệt, hủy (UC06).

    DRAFT --submit--> PENDING_APPROVAL --approve--> APPROVED --> IN_PROGRESS --> COMPLETED
    DRAFT, PENDING_APPROVAL, APPROVED --cancel--> CANCELLED

    IN_PROGRESS và COMPLETED do OfficialInspectionService tự chuyển.
    Chỉ kế hoạch DRAFT mới sửa hoặc xóa được.
    """
    model = InspectionPlan
    filter_fields = ("year", "quarter", "unit_id", "status")
    search_fields = ("code", "name")
    detail_relations = ("facilities",)

    @classmethod
    def validate(cls, db, merged, instance=None):
        quarter = merged.get("quarter")
        if quarter is not None and not 1 <= quarter <= 4:
            raise ValidationError("Dữ liệu không hợp lệ", {"quarter": "Phải từ 1 đến 4"})
        if instance is not None and instance.status != "DRAFT":
            raise LockedError("Kế hoạch đã trình hoặc đã duyệt, không được sửa")

    @classmethod
    def before_delete(cls, db, obj):
        if obj.status != "DRAFT":
            raise LockedError("Chỉ xóa được kế hoạch ở trạng thái DRAFT")

    @staticmethod
    def _require_status(plan, allowed, action):
        if plan.status not in allowed:
            raise InvalidTransitionError(
                f"Không thể {action} kế hoạch đang ở trạng thái {plan.status}",
                {"status": plan.status, "allowed": list(allowed)},
            )

    @staticmethod
    def _payload(plan):
        return {"plan_id": plan.plan_id, "code": plan.code, "unit_id": plan.unit_id}

    @classmethod
    def submit(cls, db, pk: int):
        """Trình lãnh đạo: DRAFT -> PENDING_APPROVAL."""
        plan = cls._get_or_404(db, pk)
        cls._require_status(plan, ("DRAFT",), "trình")

        active = [f for f in plan.facilities if f.status != "CANCELLED"]
        if not active:
            raise ValidationError("Kế hoạch chưa có cơ sở nào", {"facilities": "Cần ít nhất 1 cơ sở"})
        missing = sorted(f.plan_facility_id for f in active if f.scheduled_date is None)
        if missing:
            raise ValidationError(
                "Có cơ sở chưa có ngày dự kiến",
                {"missing_scheduled_date_plan_facility_ids": missing},
            )

        plan.status = "PENDING_APPROVAL"
        plan.submitted_at = utcnow()
        cls._commit(db)
        notifier.notify_managers(notifier.PLAN_SUBMITTED, cls._payload(plan))
        return cls.get_by_id(db, pk)

    @classmethod
    def approve(cls, db, pk: int, actor_id=None):
        """Lãnh đạo duyệt: PENDING_APPROVAL -> APPROVED, ghi người duyệt và thời điểm."""
        plan = cls._get_or_404(db, pk)
        cls._require_status(plan, ("PENDING_APPROVAL",), "duyệt")

        plan.status = "APPROVED"
        plan.approved_by = actor_id
        plan.approved_at = utcnow()
        cls._commit(db)
        notifier.notify_roles(notifier.PLAN_APPROVED, ["INSPECTOR"], cls._payload(plan))
        return cls.get_by_id(db, pk)

    @classmethod
    def cancel(cls, db, pk: int, reason: str, actor_id=None):
        """Lãnh đạo hủy: DRAFT, PENDING_APPROVAL hoặc APPROVED -> CANCELLED.

        Các cơ sở trong kế hoạch và các cuộc kiểm tra mới lập (PLANNED) bị hủy theo.
        Không hủy được nếu đã có cuộc kiểm tra đang hoặc đã thực hiện.
        """
        plan = cls._get_or_404(db, pk)
        cls._require_status(plan, ("DRAFT", "PENDING_APPROVAL", "APPROVED"), "hủy")

        for official in plan.official_inspections:
            if official.inspection.status in ("IN_PROGRESS", "COMPLETED"):
                raise InvalidTransitionError(
                    "Kế hoạch đã có cuộc kiểm tra đang hoặc đã thực hiện, không thể hủy",
                    {"official_inspection_id": official.inspection_id},
                )
        for official in plan.official_inspections:
            if official.inspection.status == "PLANNED":
                official.inspection.status = "CANCELLED"
                official.cancel_reason = f"Kế hoạch bị hủy: {reason}"
        for facility in plan.facilities:
            facility.status = "CANCELLED"

        plan.status = "CANCELLED"
        plan.cancel_reason = reason
        plan.cancelled_by = actor_id
        plan.cancelled_at = utcnow()
        cls._commit(db)
        notifier.notify_roles(
            notifier.PLAN_CANCELLED, ["INSPECTOR"], {**cls._payload(plan), "reason": reason}
        )
        return cls.get_by_id(db, pk)
