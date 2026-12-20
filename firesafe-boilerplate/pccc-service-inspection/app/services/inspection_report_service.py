from app.errors import InvalidTransitionError, LockedError, NotFoundError, ValidationError
from app.models import Inspection, InspectionReport, InspectionReportSignature, OfficialInspection

from . import notifier
from .base_service import BaseService, utcnow
from .comparison import compare
from .report_builder import build_report


class InspectionReportService(BaseService):
    """Biên bản kiểm tra (UC06.06 đến UC06.09).

    Luồng:
        generate-report (hoặc lập thủ công)            -> DRAFT
        sign-officer       (cán bộ ký)                 -> PARTIALLY_SIGNED
        sign-facility      (đại diện cơ sở ký)         -> SIGNED
        refuse-facility    (cơ sở từ chối, lý do+ảnh)  -> REFUSED
        send               (bản sao cho cơ sở + Manager, từ SIGNED hoặc REFUSED) -> SENT

    Chỉ lập biên bản khi cuộc kiểm tra đã COMPLETED. Chỉ sửa, xóa khi biên bản còn DRAFT.
    Mỗi cuộc kiểm tra có tối đa 1 biên bản (409 nếu trùng).
    """
    model = InspectionReport
    filter_fields = ("official_inspection_id", "status", "report_no")
    range_fields = ("report_date",)
    search_fields = ("report_no", "content", "conclusion")
    detail_relations = ("signatures",)

    # ------------------------------------------------------------ CRUD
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

    # ---------------------------------------------------------- tiện ích
    @staticmethod
    def _require_status(report, allowed, action):
        if report.status not in allowed:
            raise InvalidTransitionError(
                f"Không thể {action}: biên bản đang {report.status}",
                {"status": report.status, "allowed": list(allowed)},
            )

    @staticmethod
    def _facility_id(db, report):
        return db.get(Inspection, report.official_inspection_id).facility_id

    @staticmethod
    def _add_signature(db, report, role, decision, actor_id, data):
        db.add(InspectionReportSignature(
            report_id=report.inspection_report_id,
            signer_role=role,
            decision=decision,
            signer_user_id=actor_id,
            signed_at=utcnow(),
            **data,
        ))

    # -------------------------------------------- UC06.06: tự tạo dự thảo
    @classmethod
    def generate(cls, db, official_inspection_id: int):
        """Tạo dự thảo biên bản từ kết quả kiểm tra và đối chiếu với phiếu tự kiểm tra.

        Gọi lại khi biên bản còn DRAFT thì làm mới nội dung; đã có chữ ký thì không tạo lại.
        """
        official = db.get(OfficialInspection, official_inspection_id)
        if official is None:
            raise NotFoundError(f"Không tìm thấy OfficialInspection id={official_inspection_id}")

        status = official.inspection.status
        if status != "COMPLETED":
            raise InvalidTransitionError(
                "Chỉ tạo dự thảo biên bản khi cuộc kiểm tra đã kết thúc", {"status": status}
            )
        report = official.report
        if report is not None and report.status != "DRAFT":
            raise InvalidTransitionError(
                "Biên bản đã có chữ ký hoặc đã gửi, không thể tạo lại dự thảo",
                {"status": report.status},
            )

        content, conclusion = build_report(official, compare(db, official))
        now = utcnow()
        if report is None:
            report = InspectionReport(
                official_inspection_id=official.inspection_id,
                report_no=f"BB-{official.code}"[:100],
                report_date=now.date(),
                content=content,
                conclusion=conclusion,
                status="DRAFT",
                generated_at=now,
            )
            db.add(report)
        else:
            report.content = content
            report.conclusion = conclusion
            report.generated_at = now
        cls._commit(db)
        return cls.get_by_id(db, report.inspection_report_id)

    # ------------------------------------------- UC06.07: cùng ký xác nhận
    @classmethod
    def sign_officer(cls, db, pk: int, data: dict, actor_id=None):
        """Cán bộ ký: DRAFT -> PARTIALLY_SIGNED. Biên bản phải có nội dung."""
        report = cls._get_or_404(db, pk)
        cls._require_status(report, ("DRAFT",), "ký (cán bộ)")
        if not (report.content or "").strip():
            raise ValidationError(
                "Biên bản chưa có nội dung", {"content": "Cần có nội dung biên bản trước khi ký"}
            )
        cls._add_signature(db, report, "OFFICER", "SIGNED", actor_id, data)
        report.status = "PARTIALLY_SIGNED"
        cls._commit(db)
        return cls.get_by_id(db, pk)

    @classmethod
    def sign_facility(cls, db, pk: int, data: dict, actor_id=None):
        """Đại diện cơ sở ký: PARTIALLY_SIGNED -> SIGNED. Chỉ ký sau khi cán bộ đã ký."""
        report = cls._get_or_404(db, pk)
        cls._require_status(report, ("PARTIALLY_SIGNED",), "ký (đại diện cơ sở), cần cán bộ ký trước")
        cls._add_signature(db, report, "FACILITY", "SIGNED", actor_id, data)
        report.status = "SIGNED"
        cls._commit(db)
        return cls.get_by_id(db, pk)

    # --------------------------------------------- UC06.08: từ chối ký
    @classmethod
    def refuse_facility(cls, db, pk: int, data: dict, actor_id=None):
        """Cơ sở từ chối ký: PARTIALLY_SIGNED -> REFUSED, ghi lý do và ảnh minh chứng."""
        report = cls._get_or_404(db, pk)
        cls._require_status(report, ("PARTIALLY_SIGNED",), "ghi nhận từ chối ký, cần cán bộ ký trước")
        cls._add_signature(db, report, "FACILITY", "REFUSED", actor_id, data)
        report.status = "REFUSED"
        cls._commit(db)

        notifier.notify_roles(
            notifier.REPORT_REFUSED,
            ["MANAGER"],
            {
                "report_id": report.inspection_report_id,
                "report_no": report.report_no,
                "facility_id": cls._facility_id(db, report),
                "refusal_reason": data["refusal_reason"],
            },
        )
        return cls.get_by_id(db, pk)

    # ------------------------------- UC06.09: gửi bản sao cho cơ sở và Manager
    @classmethod
    def send(cls, db, pk: int, actor_id=None):
        """Gửi bản sao: SIGNED hoặc REFUSED -> SENT; báo chủ cơ sở và Manager.

        Biên bản có cơ sở từ chối ký vẫn được gửi (kèm lý do từ chối).
        """
        report = cls._get_or_404(db, pk)
        cls._require_status(report, ("SIGNED", "REFUSED"), "gửi")
        refused = report.status == "REFUSED"

        report.status = "SENT"
        report.sent_at = utcnow()
        report.sent_by = actor_id
        cls._commit(db)

        notifier.notify_roles(
            notifier.REPORT_SENT,
            ["FACILITY_OWNER", "MANAGER"],
            {
                "report_id": report.inspection_report_id,
                "report_no": report.report_no,
                "facility_id": cls._facility_id(db, report),
                "facility_refused_to_sign": refused,
            },
        )
        return cls.get_by_id(db, pk)
