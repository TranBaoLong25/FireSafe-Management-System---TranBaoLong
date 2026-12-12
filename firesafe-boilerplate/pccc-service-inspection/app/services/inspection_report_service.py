from app.errors import InvalidTransitionError, LockedError, ValidationError
from app.models import Inspection, InspectionReport

from . import notifier
from .base_service import BaseService, utcnow


class InspectionReportService(BaseService):
    """CRUD biên bản kiểm tra và hai hành động ký, gửi (UC06).

    DRAFT --sign--> SIGNED --send--> SENT
    Chỉ lập biên bản khi cuộc kiểm tra đã COMPLETED. Chỉ sửa, xóa khi biên bản còn DRAFT.
    Mỗi cuộc kiểm tra có tối đa 1 biên bản (409 nếu trùng).
    """
    model = InspectionReport
    filter_fields = ("official_inspection_id", "status", "report_no")
    range_fields = ("report_date",)
    search_fields = ("report_no", "content", "conclusion", "facility_representative")

    @classmethod
    def validate(cls, db, merged, instance=None):
        if instance is None:
            inspection = db.get(Inspection, merged["official_inspection_id"])
            if inspection.status != "COMPLETED":
                raise ValidationError(
                    "Dữ liệu không hợp lệ",
                    {"official_inspection_id": "Chỉ lập biên bản khi cuộc kiểm tra đã kết thúc"},
                )
        elif instance.status != "DRAFT":
            raise LockedError("Biên bản đã ký, không được sửa")

    @classmethod
    def before_delete(cls, db, obj):
        if obj.status != "DRAFT":
            raise LockedError("Biên bản đã ký, không được xóa")

    @classmethod
    def sign(cls, db, pk: int, signed_file_url: str, facility_representative=None, actor_id=None):
        """Ký biên bản: DRAFT -> SIGNED. Cần file đã ký; ghi người ký và thời điểm."""
        report = cls._get_or_404(db, pk)
        if report.status != "DRAFT":
            raise InvalidTransitionError(
                f"Chỉ ký biên bản đang DRAFT, biên bản này đang {report.status}",
                {"status": report.status},
            )
        inspection = db.get(Inspection, report.official_inspection_id)
        if inspection.status != "COMPLETED":
            raise InvalidTransitionError(
                "Chỉ ký biên bản khi cuộc kiểm tra đã kết thúc", {"status": inspection.status}
            )

        report.status = "SIGNED"
        report.signed_file_url = signed_file_url
        if facility_representative:
            report.facility_representative = facility_representative
        report.signed_by = actor_id
        report.signed_at = utcnow()
        cls._commit(db)
        return cls.get_by_id(db, pk)

    @classmethod
    def send(cls, db, pk: int):
        """Gửi biên bản cho cơ sở: SIGNED -> SENT và báo chủ cơ sở."""
        report = cls._get_or_404(db, pk)
        if report.status != "SIGNED":
            raise InvalidTransitionError(
                f"Chỉ gửi biên bản đã ký (SIGNED), biên bản này đang {report.status}",
                {"status": report.status},
            )
        inspection = db.get(Inspection, report.official_inspection_id)

        report.status = "SENT"
        cls._commit(db)
        notifier.notify_roles(
            notifier.REPORT_SENT,
            ["FACILITY_OWNER"],
            {
                "report_id": report.inspection_report_id,
                "report_no": report.report_no,
                "facility_id": inspection.facility_id,
            },
        )
        return cls.get_by_id(db, pk)
