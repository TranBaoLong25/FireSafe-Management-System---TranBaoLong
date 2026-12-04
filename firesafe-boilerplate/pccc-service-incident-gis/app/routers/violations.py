from fastapi import APIRouter
from firesafe_common import crud_router

from app.core.database import db
from app.core.deps import auth
from app.schemas.violations import PenaltyBody, PenaltyIn, ViolationIn
from app.services.violations import mark_violation_processing

router = APIRouter()
router.include_router(crud_router(
    db, auth, path="/violations", table="violations", perm="violation", create=ViolationIn,
    filterable=("facility_id", "finding_id", "severity", "status"), order_by=("-detected_date", "code"),
    tags=["UC07 vi phạm"]))
router.include_router(crud_router(
    db, auth, path="/violations/{violation_id}/penalties", table="administrative_penalties", perm="penalty",
    create=PenaltyBody, scope=("violation_id",), only=("list", "create"), order_by=("-decision_date",),
    after_create=mark_violation_processing, tags=["UC07 xử phạt"]))
router.include_router(crud_router(
    db, auth, path="/penalties", table="administrative_penalties", perm="penalty", create=PenaltyIn,
    filterable=("violation_id", "penalty_form", "payment_status"), order_by=("-decision_date",),
    after_create=mark_violation_processing, tags=["UC07 xử phạt"]))
