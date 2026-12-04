from uuid import UUID

from fastapi import APIRouter, Depends
from firesafe_common import crud_router

from app.core.database import db
from app.core.deps import auth
from app.schemas.findings import FindingIn
from app.schemas.recommendations import EscalateIn, ExtendIn, RecommendationIn, ReportDoneIn, VerifyIn
from app.services import findings as svc

router = APIRouter()
router.include_router(crud_router(
    db, auth, path="/findings", table="findings", perm="finding", create=FindingIn,
    filterable=("facility_id", "source_type", "severity", "status"), order_by=("-detected_at",), tags=["UC07 tồn tại"]))

# ---- UC07.01–07.03 Kiến nghị khắc phục ----
rec = APIRouter(tags=["UC07 kiến nghị"])
can_read, can_write = auth.require("finding:read"), auth.require("finding:write")
can_report = auth.require("finding:write", "remediation:write")  # chủ cơ sở có remediation:write


def _mark_overdue_then(c=Depends(db.conn)):
    svc.mark_overdue(c)
    return c


# Xem: danh sách theo tồn tại hoặc toàn bộ (lọc ?status=&finding_id=), xem 1 kiến nghị
rec.include_router(crud_router(
    db, auth, path="/findings/{finding_id}/recommendations", table="recommendations", perm="finding",
    create=RecommendationIn, scope=("finding_id",), only=("list",), order_by=("deadline",)),
    dependencies=[Depends(_mark_overdue_then)])
rec.include_router(crud_router(
    db, auth, path="/recommendations", table="recommendations", perm="finding", create=RecommendationIn,
    filterable=("finding_id", "status"), only=("list", "get"), order_by=("deadline",)),
    dependencies=[Depends(_mark_overdue_then)])


@rec.post("/findings/{finding_id}/recommendations", status_code=201, summary="Lập kiến nghị kèm thời hạn khắc phục")
def create(finding_id: UUID, body: RecommendationIn, c=Depends(db.conn), u=Depends(can_write)):
    return {"data": svc.create(c, finding_id, body, u)}


@rec.post("/recommendations/{rec_id}/send", summary="Gửi cho cơ sở: MỚI_GHI_NHẬN → CHỜ_KHẮC_PHỤC")
def send(rec_id: UUID, c=Depends(db.conn), _=Depends(can_write)):
    return {"data": svc.send(c, rec_id)}


@rec.post("/recommendations/{rec_id}/report-done", summary="Cơ sở báo đã khắc phục → CHỜ_XÁC_MINH")
def report_done(rec_id: UUID, body: ReportDoneIn, c=Depends(db.conn), _=Depends(can_report)):
    return {"data": svc.report_done(c, rec_id, body)}


@rec.post("/recommendations/{rec_id}/verify", summary="Xác minh: đạt → ĐÃ_KHẮC_PHỤC, chưa đạt → CHỜ_KHẮC_PHỤC")
def verify(rec_id: UUID, body: VerifyIn, c=Depends(db.conn), u=Depends(can_write)):
    return {"data": svc.verify(c, rec_id, body, u)}


@rec.post("/recommendations/{rec_id}/extend", summary="Gia hạn (lưu lịch sử và lý do)")
def extend(rec_id: UUID, body: ExtendIn, c=Depends(db.conn), u=Depends(can_write)):
    return {"data": svc.extend(c, rec_id, body, u)}


@rec.get("/recommendations/{rec_id}/extensions", summary="Lịch sử gia hạn")
def extensions(rec_id: UUID, c=Depends(db.conn), _=Depends(can_read)):
    return {"data": svc.extensions(c, rec_id)}


@rec.post("/recommendations/{rec_id}/escalate", summary="Không khắc phục → CHUYỂN_XỬ_LÝ_VI_PHẠM, tạo vi phạm")
def escalate(rec_id: UUID, body: EscalateIn, c=Depends(db.conn), _=Depends(can_write)):
    return {"data": svc.escalate(c, rec_id, body)}


router.include_router(rec)
