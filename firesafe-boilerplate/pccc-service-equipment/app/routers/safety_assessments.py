from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.common import Envelope
from app.schemas.facility_safety_condition import FacilitySafetyConditionOut
from app.schemas.safety_assessment import FacilitySafetyAssessmentOut, SafetyAssessmentBody
from app.services.safety_assessment_service import SafetyAssessmentService

READ, WRITE = "safety:read", "safety:write"
router = APIRouter(prefix="/safety-assessments", tags=["Đánh giá an toàn của cơ sở"])


def _user_id(payload: dict) -> Optional[int]:
    """Mã người dùng lấy từ claim `sub` của token (không phải số thì bỏ trống)."""
    try:
        return int(payload.get("sub"))
    except (TypeError, ValueError):
        return None


@router.get(
    "/{facility_id}", response_model=Envelope[FacilitySafetyAssessmentOut],
    summary="Kết quả đánh giá an toàn PCCC của một cơ sở (UC04)",
    description=(
        "Liệt kê mọi điều kiện trong danh mục kèm kết quả của cơ sở (điều kiện chưa đánh giá "
        "là NOT_ASSESSED) và kết luận chung `overall_result`: FAIL nếu có điều kiện không đạt, "
        "PASS nếu đạt tất cả, INCOMPLETE nếu chưa đánh giá đủ."
    ),
    dependencies=[Depends(require_permission(READ))],
)
def get_facility_assessment(
    facility_id: int,
    facility_type_id: Optional[int] = Query(
        None, description="Chỉ xét điều kiện áp dụng cho loại cơ sở này"),
    db: Session = Depends(get_db),
):
    return {"data": SafetyAssessmentService.summary(db, facility_id, facility_type_id)}


@router.put(
    "/{facility_id}/conditions/{safety_condition_id}",
    response_model=Envelope[FacilitySafetyConditionOut],
    summary="Đánh giá đạt / không đạt một điều kiện cho cơ sở (UC04)",
    description=(
        "Chưa có kết quả thì tạo mới, có rồi thì cập nhật. Người đánh giá lấy từ token, "
        "thời điểm đánh giá lấy theo giờ máy chủ. `note` và `evidence_url` được ghi đè."
    ),
)
def assess_condition(
    facility_id: int,
    safety_condition_id: int,
    body: SafetyAssessmentBody,
    user: dict = Depends(require_permission(WRITE)),
    db: Session = Depends(get_db),
):
    return {"data": SafetyAssessmentService.assess(
        db, facility_id, safety_condition_id,
        status=body.compliance_status, note=body.note, evidence_url=body.evidence_url,
        assessed_by=_user_id(user))}
