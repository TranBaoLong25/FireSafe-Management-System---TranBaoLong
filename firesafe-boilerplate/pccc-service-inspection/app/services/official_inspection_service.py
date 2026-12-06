from app.errors import ValidationError
from app.models import Inspection, InspectionPlanFacility, OfficialInspection

from .base_service import BaseService
from .inspection_service import apply_parent_filters


class OfficialInspectionService(BaseService):
    """CRUD cuộc kiểm tra của Công an (UC06).

    Tạo cuộc kiểm tra: trước hết tạo bản ghi cha ở `inspections`
    (inspection_kind = OFFICIAL), sau đó truyền `inspection_id` đó vào đây.
    """
    model = OfficialInspection
    filter_fields = (
        "inspection_type", "plan_id", "plan_facility_id",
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

    @classmethod
    def validate(cls, db, merged, instance=None):
        parent = db.get(Inspection, merged["inspection_id"])
        if instance is None and parent.inspection_kind != "OFFICIAL":
            raise ValidationError(
                "Dữ liệu không hợp lệ",
                {"inspection_id": "Bản ghi cha phải có inspection_kind = OFFICIAL"},
            )

        start, end = merged.get("start_time"), merged.get("end_time")
        if start and end and end < start:
            raise ValidationError(
                "Dữ liệu không hợp lệ", {"end_time": "Phải sau hoặc bằng start_time"}
            )

        plan_facility_id = merged.get("plan_facility_id")
        if plan_facility_id is not None:
            if merged.get("plan_id") is None:
                raise ValidationError(
                    "Dữ liệu không hợp lệ", {"plan_id": "Bắt buộc khi có plan_facility_id"}
                )
            pf = db.get(InspectionPlanFacility, plan_facility_id)
            if pf.plan_id != merged["plan_id"]:
                raise ValidationError(
                    "Dữ liệu không hợp lệ",
                    {"plan_facility_id": "Không thuộc kế hoạch plan_id đã chọn"},
                )
            if pf.facility_id != parent.facility_id:
                raise ValidationError(
                    "Dữ liệu không hợp lệ",
                    {"plan_facility_id": "Cơ sở không khớp với cơ sở của cuộc kiểm tra"},
                )
