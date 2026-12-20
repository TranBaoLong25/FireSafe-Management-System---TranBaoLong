from app.errors import InvalidTransitionError, LockedError, ValidationError
from app.models import (
    Inspection, InspectionPlan, InspectionPlanFacility, InspectionTemplate,
    InspectionTemplateItem, OfficialInspection,
)

from . import notifier
from .base_service import BaseService, to_dict, utcnow
from .comparison import compare
from .inspection_service import apply_parent_filters


class OfficialInspectionService(BaseService):
    """CRUD cuộc kiểm tra của Công an (UC06) và các hành động bắt đầu, kết thúc, hủy.

    PLANNED --start--> IN_PROGRESS --complete--> COMPLETED
    PLANNED, IN_PROGRESS --cancel--> CANCELLED

    Tạo cuộc kiểm tra: trước hết tạo bản ghi cha ở `inspections`
    (inspection_kind = OFFICIAL), sau đó truyền `inspection_id` đó vào đây.
    Việc tạo sẽ đưa bản ghi cha sang PLANNED và dòng kế hoạch sang ASSIGNED.
    Thành viên đoàn ghi trước khi start (xem InspectionTeamMemberService).
    """
    model = OfficialInspection
    filter_fields = (
        "inspection_type", "plan_id", "plan_facility_id", "template_id",
        "lead_inspector_id", "management_unit_id",
    )
    range_fields = ("decision_date", "scheduled_date")
    search_fields = ("code", "decision_no")
    detail_relations = ("inspection", "team_members", "report")

    @classmethod
    def _base_query(cls, db, filters):
        query = db.query(OfficialInspection).join(
            Inspection, Inspection.inspection_id == OfficialInspection.inspection_id
        )
        return apply_parent_filters(query, filters)

    # ------------------------------------------------------------ CRUD
    @classmethod
    def validate(cls, db, merged, instance=None):
        parent = db.get(Inspection, merged["inspection_id"])
        if instance is None:
            if parent.inspection_kind != "OFFICIAL":
                raise ValidationError(
                    "Dữ liệu không hợp lệ",
                    {"inspection_id": "Bản ghi cha phải có inspection_kind = OFFICIAL"},
                )
            if parent.status != "DRAFT":
                raise ValidationError(
                    "Dữ liệu không hợp lệ",
                    {"inspection_id": "Bản ghi cha đã được dùng cho một cuộc kiểm tra"},
                )
        elif parent.status not in ("PLANNED", "IN_PROGRESS"):
            raise LockedError("Cuộc kiểm tra đã kết thúc hoặc đã hủy, không được sửa")

        errors = {}

        plan = db.get(InspectionPlan, merged["plan_id"]) if merged.get("plan_id") else None
        if plan is not None and instance is None and plan.status not in ("APPROVED", "IN_PROGRESS"):
            errors["plan_id"] = f"Kế hoạch chưa được duyệt hoặc đã bị hủy (đang {plan.status})"

        plan_facility_id = merged.get("plan_facility_id")
        if plan_facility_id is not None:
            if merged.get("plan_id") is None:
                errors["plan_id"] = "Bắt buộc khi có plan_facility_id"
            else:
                pf = db.get(InspectionPlanFacility, plan_facility_id)
                if pf.plan_id != merged["plan_id"]:
                    errors["plan_facility_id"] = "Không thuộc kế hoạch plan_id đã chọn"
                elif pf.facility_id != parent.facility_id:
                    errors["plan_facility_id"] = "Cơ sở không khớp với cơ sở của cuộc kiểm tra"
                elif instance is None and pf.status != "NOT_STARTED":
                    errors["plan_facility_id"] = f"Cơ sở trong kế hoạch đã {pf.status}"

        if merged.get("template_id") is not None:
            template = db.get(InspectionTemplate, merged["template_id"])
            if template.inspection_kind != "OFFICIAL":
                errors["template_id"] = "Phải dùng mẫu có inspection_kind = OFFICIAL"

        if errors:
            raise ValidationError("Dữ liệu không hợp lệ", errors)

    @classmethod
    def create(cls, db, data: dict):
        """Tạo cuộc kiểm tra: cha -> PLANNED, dòng kế hoạch -> ASSIGNED (một giao dịch)."""
        cls._check_foreign_keys(db, data)
        cls.validate(db, dict(data), None)

        db.get(Inspection, data["inspection_id"]).status = "PLANNED"
        if data.get("plan_facility_id") is not None:
            db.get(InspectionPlanFacility, data["plan_facility_id"]).status = "ASSIGNED"

        obj = cls.model(**data)
        db.add(obj)
        cls._commit(db)
        return to_dict(obj)

    # --------------------------------------------------------- hành động
    @staticmethod
    def _require_status(obj, allowed, action):
        status = obj.inspection.status
        if status not in allowed:
            raise InvalidTransitionError(
                f"Không thể {action} cuộc kiểm tra đang ở trạng thái {status}",
                {"status": status, "allowed": list(allowed)},
            )

    @staticmethod
    def _sync_plan(plan):
        """Kế hoạch IN_PROGRESS tự sang COMPLETED khi mọi cơ sở đã kiểm tra hoặc bị hủy."""
        if plan is None or plan.status != "IN_PROGRESS":
            return
        if all(f.status in ("INSPECTED", "CANCELLED") for f in plan.facilities):
            plan.status = "COMPLETED"

    @classmethod
    def comparison(cls, db, pk: int, self_inspection_id=None):
        """Đối chiếu kết quả với phiếu tự kiểm tra của cơ sở (UC06.05)."""
        return compare(db, cls._get_or_404(db, pk), self_inspection_id)

    @classmethod
    def start(cls, db, pk: int):
        """Bắt đầu kiểm tra: PLANNED -> IN_PROGRESS, ghi start_time."""
        obj = cls._get_or_404(db, pk)
        cls._require_status(obj, ("PLANNED",), "bắt đầu")

        leaders = [m for m in obj.team_members if m.role == "LEADER"]
        if len(leaders) != 1:
            raise ValidationError(
                "Chưa phân công đủ đoàn kiểm tra",
                {"team_members": "Cần đúng 1 trưởng đoàn trước khi bắt đầu"},
            )
        plan = obj.plan
        if plan is not None and plan.status not in ("APPROVED", "IN_PROGRESS"):
            raise InvalidTransitionError(
                f"Kế hoạch chưa được duyệt hoặc đã bị hủy (đang {plan.status})",
                {"plan_status": plan.status},
            )

        obj.inspection.status = "IN_PROGRESS"
        obj.start_time = utcnow()
        if plan is not None and plan.status == "APPROVED":
            plan.status = "IN_PROGRESS"
        cls._commit(db)
        return cls.get_by_id(db, pk)

    @classmethod
    def complete(cls, db, pk: int, overall_result: str):
        """Kết thúc kiểm tra: IN_PROGRESS -> COMPLETED, ghi end_time và kết luận chung."""
        obj = cls._get_or_404(db, pk)
        cls._require_status(obj, ("IN_PROGRESS",), "kết thúc")
        parent = obj.inspection

        if obj.template_id is not None:
            item_ids = {
                i.template_item_id
                for i in db.query(InspectionTemplateItem)
                .filter(InspectionTemplateItem.template_id == obj.template_id)
                .all()
            }
            answered = {r.template_item_id for r in parent.result_items}
            missing = sorted(item_ids - answered)
            if missing:
                raise ValidationError(
                    "Chưa ghi kết quả hết các mục", {"missing_template_item_ids": missing}
                )

        parent.status = "COMPLETED"
        parent.overall_result = overall_result
        obj.end_time = utcnow()
        if obj.plan_facility is not None:
            obj.plan_facility.status = "INSPECTED"
        cls._sync_plan(obj.plan)
        cls._commit(db)

        notifier.notify_managers(
            notifier.INSPECTION_COMPLETED,
            {
                "official_inspection_id": obj.inspection_id,
                "code": obj.code,
                "facility_id": parent.facility_id,
                "overall_result": overall_result,
            },
        )
        return cls.get_by_id(db, pk)

    @classmethod
    def cancel(cls, db, pk: int, reason: str):
        """Hủy: PLANNED hoặc IN_PROGRESS -> CANCELLED, dòng kế hoạch -> CANCELLED."""
        obj = cls._get_or_404(db, pk)
        cls._require_status(obj, ("PLANNED", "IN_PROGRESS"), "hủy")

        obj.inspection.status = "CANCELLED"
        obj.cancel_reason = reason
        if obj.plan_facility is not None and obj.plan_facility.status != "INSPECTED":
            obj.plan_facility.status = "CANCELLED"
        cls._sync_plan(obj.plan)
        cls._commit(db)
        return cls.get_by_id(db, pk)
