from fastapi import APIRouter
from firesafe_common import crud_router

from app.core.database import db
from app.core.deps import auth
from app.schemas.incidents import AttachmentIn, IncidentIn, InvestigationIn, ResponseIn
from app.services.incidents import mark_incident_handling

TAGS = ["UC08 sự cố"]
router = APIRouter()
router.include_router(crud_router(
    db, auth, path="/incidents", table="incidents", perm="incident", create=IncidentIn,
    filterable=("incident_type", "status", "level", "facility_id"), order_by=("-occurred_at",), tags=TAGS))
# Dữ liệu con của 1 sự cố: thêm / xem / sửa / xóa dưới /incidents/{incident_id}/...
for sub, table, model, hook in [("responses", "incident_responses", ResponseIn, mark_incident_handling),
                                ("investigations", "incident_investigations", InvestigationIn, None),
                                ("attachments", "incident_attachments", AttachmentIn, None)]:
    router.include_router(crud_router(
        db, auth, path=f"/incidents/{{incident_id}}/{sub}", table=table, perm="incident", create=model,
        scope=("incident_id",), after_create=hook, tags=TAGS))
