from fastapi import APIRouter
from firesafe_common import crud_router
from pydantic import BaseModel

from app.core.database import db
from app.core.deps import auth


class _NoCreate(BaseModel):
    pass


router = APIRouter()
router.include_router(crud_router(
    db, auth, path="/audit-logs", table="audit_logs", perm="audit", create=_NoCreate, only=("list", "get"),
    filterable=("user_id", "action", "resource_type"), order_by=("-performed_at",), tags=["UC01 nhật ký"]))
