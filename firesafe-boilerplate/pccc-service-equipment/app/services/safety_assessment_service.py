"""Đánh giá an toàn PCCC của một cơ sở theo danh mục điều kiện (UC04).

Danh mục điều kiện nằm ở bảng safety_conditions; kết quả đánh giá của từng cơ sở nằm ở
bảng facility_safety_conditions (mỗi cặp cơ sở + điều kiện một dòng).
facility_id thuộc pccc-service-facility nên service này không kiểm tra cơ sở có tồn tại hay không.
"""
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.errors import NotFoundError
from app.models import FacilitySafetyCondition, SafetyCondition

from . import uc04_rules as rules
from .base_service import BaseService, to_dict


class SafetyAssessmentService:

    @staticmethod
    def summary(db: Session, facility_id: int, facility_type_id: Optional[int] = None) -> dict:
        """Bảng đánh giá của cơ sở: mọi điều kiện trong danh mục kèm kết quả, và kết luận chung.

        Điều kiện chưa có kết quả được tính là NOT_ASSESSED.
        Có facility_type_id thì chỉ xét điều kiện áp dụng cho loại cơ sở đó
        (applicable_facility_types bỏ trống = áp dụng cho mọi loại).
        """
        conditions = db.query(SafetyCondition).order_by(SafetyCondition.code.asc()).all()
        if facility_type_id is not None:
            conditions = [
                c for c in conditions
                if not c.applicable_facility_types or facility_type_id in c.applicable_facility_types
            ]

        records = {
            r.safety_condition_id: r
            for r in db.query(FacilitySafetyCondition)
            .filter(FacilitySafetyCondition.facility_id == facility_id).all()
        }

        items = []
        for c in conditions:
            r = records.get(c.safety_condition_id)
            items.append({
                "safety_condition_id": c.safety_condition_id,
                "code": c.code,
                "name": c.name,
                "category": c.category,
                "compliance_status": r.compliance_status if r else "NOT_ASSESSED",
                "assessed_at": r.assessed_at if r else None,
                "assessed_by": r.assessed_by if r else None,
                "note": r.note if r else None,
                "evidence_url": r.evidence_url if r else None,
            })

        passed = sum(1 for i in items if i["compliance_status"] == "PASS")
        failed = sum(1 for i in items if i["compliance_status"] == "FAIL")
        total = len(items)
        return {
            "facility_id": facility_id,
            "overall_result": rules.overall_result(passed, failed, total),
            "counts": {
                "total": total,
                "passed": passed,
                "failed": failed,
                "not_assessed": total - passed - failed,
            },
            "items": items,
        }

    @staticmethod
    def assess(db: Session, facility_id: int, safety_condition_id: int, *,
               status: str, note: Optional[str], evidence_url: Optional[str],
               assessed_by: Optional[int]) -> dict:
        """Ghi kết quả đánh giá PASS / FAIL của cơ sở với một điều kiện.

        Chưa có kết quả thì tạo mới, có rồi thì cập nhật (không bao giờ tạo bản ghi thứ hai
        cho cùng cặp). Thời điểm đánh giá lấy theo giờ máy chủ (UTC); note và evidence_url
        được ghi đè bằng giá trị gửi lên (không gửi = xóa).
        """
        if db.get(SafetyCondition, safety_condition_id) is None:
            raise NotFoundError(f"Không tìm thấy SafetyCondition id={safety_condition_id}")

        record = (
            db.query(FacilitySafetyCondition)
            .filter(FacilitySafetyCondition.facility_id == facility_id,
                    FacilitySafetyCondition.safety_condition_id == safety_condition_id)
            .first()
        )
        if record is None:
            record = FacilitySafetyCondition(
                facility_id=facility_id, safety_condition_id=safety_condition_id)
            db.add(record)

        record.compliance_status = status
        record.assessed_at = datetime.now(timezone.utc).replace(tzinfo=None)
        record.assessed_by = assessed_by
        record.note = note
        record.evidence_url = evidence_url
        BaseService._commit(db)
        return to_dict(record)
