from fastapi import APIRouter
from firesafe_common import crud_router

from app.core.database import db
from app.core.deps import auth
from app.schemas.findings import FindingIn

router = APIRouter()
router.include_router(crud_router(
    db, auth, path="/findings", table="findings", perm="finding", create=FindingIn,
    filterable=("facility_id", "source_type", "severity", "status"), order_by=("-detected_at",), tags=["UC07 tồn tại"]))
