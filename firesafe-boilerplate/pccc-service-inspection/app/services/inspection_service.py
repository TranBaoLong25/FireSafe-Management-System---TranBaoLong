from app.errors import LockedError, ValidationError
from app.models import Inspection

from .base_service import BaseService


def apply_parent_filters(query, filters: dict):
    """Lọc theo cột của bảng cha `inspections` (dùng cho phiếu tự kiểm tra
    và cuộc kiểm tra của Công an)."""
    for f in ("facility_id", "status", "overall_result"):
        if filters.get(f) is not None:
            query = query.filter(getattr(Inspection, f) == filters[f])
    if filters.get("inspection_date_from") is not None:
        query = query.filter(Inspection.inspection_date >= filters["inspection_date_from"])
    if filters.get("inspection_date_to") is not None:
        query = query.filter(Inspection.inspection_date <= filters["inspection_date_to"])
    return query


class InspectionService(BaseService):
    """CRUD bảng cha `inspections`.

    Trạng thái của bản ghi cha chỉ đổi qua API nghiệp vụ:
    - SELF:     submit, receive
    - OFFICIAL: lập cuộc kiểm tra (-> PLANNED), start, complete, cancel
    """
    model = Inspection
    filter_fields = ("inspection_kind", "facility_id", "status", "overall_result")
    range_fields = ("inspection_date",)
    detail_relations = ("self_inspection", "official_inspection", "result_items")

    @classmethod
    def validate(cls, db, merged, instance=None):
        kind = merged.get("inspection_kind")

        if kind == "OFFICIAL":
            if instance is None:
                if merged.get("status", "DRAFT") != "DRAFT":
                    raise ValidationError(
                        "Dữ liệu không hợp lệ",
                        {"status": "Cuộc kiểm tra mới tạo phải ở trạng thái DRAFT"},
                    )
            elif merged.get("status") != instance.status:
                raise ValidationError(
                    "Dữ liệu không hợp lệ",
                    {"status": "Không đổi trạng thái trực tiếp, hãy dùng API start, complete hoặc cancel"},
                )
            return

        if kind != "SELF":
            return
        if instance is None:
            if merged.get("status", "DRAFT") != "DRAFT":
                raise ValidationError(
                    "Dữ liệu không hợp lệ",
                    {"status": "Phiếu tự kiểm tra mới tạo phải ở trạng thái DRAFT"},
                )
        elif instance.status != "DRAFT":
            raise LockedError("Phiếu đã gửi, không được sửa")
        elif merged.get("status") != instance.status:
            raise ValidationError(
                "Dữ liệu không hợp lệ",
                {"status": "Không đổi trạng thái trực tiếp, hãy dùng API submit"},
            )

    @classmethod
    def before_delete(cls, db, obj):
        if obj.inspection_kind == "SELF" and obj.status != "DRAFT":
            raise LockedError("Phiếu đã gửi, không được xóa")
        if obj.inspection_kind == "OFFICIAL" and obj.status in ("IN_PROGRESS", "COMPLETED"):
            raise LockedError("Cuộc kiểm tra đã bắt đầu, không được xóa")
