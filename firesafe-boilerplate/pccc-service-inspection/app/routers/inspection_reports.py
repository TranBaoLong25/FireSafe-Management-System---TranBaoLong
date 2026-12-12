from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission, user_id_of
from app.database import get_db
from app.schemas.actions import SignBody
from app.schemas.common import Envelope, Page, ReportStatus
from app.schemas.inspection_report import (
    InspectionReportCreate, InspectionReportOut, InspectionReportUpdate,
)
from app.services import InspectionReportService

from .common import ListParams, add_crud_routes

READ, WRITE = "inspection:read", "inspection:write"
router = APIRouter(prefix="/inspection-reports", tags=["Biên bản kiểm tra"])


@router.get("", response_model=Page[InspectionReportOut], summary="Danh sách biên bản",
            dependencies=[Depends(require_permission(READ))])
def list_reports(
    params: ListParams = Depends(),
    official_inspection_id: Optional[int] = None,
    status: Optional[ReportStatus] = None,
    report_no: Optional[str] = None,
    report_date_from: Optional[date] = None,
    report_date_to: Optional[date] = None,
    db: Session = Depends(get_db),
):
    return params.run(InspectionReportService, db,
                      official_inspection_id=official_inspection_id, status=status,
                      report_no=report_no, report_date_from=report_date_from,
                      report_date_to=report_date_to)


@router.post("/{item_id}/sign", response_model=Envelope[InspectionReportOut],
             summary="Ký biên bản (DRAFT -> SIGNED), kèm file đã ký")
def sign_report(
    item_id: int,
    body: SignBody,
    db: Session = Depends(get_db),
    user: dict = Depends(require_permission(WRITE)),
):
    return {"data": InspectionReportService.sign(
        db, item_id, body.signed_file_url, body.facility_representative, user_id_of(user)
    )}


@router.post("/{item_id}/send", response_model=Envelope[InspectionReportOut],
             summary="Gửi biên bản cho cơ sở (SIGNED -> SENT)",
             dependencies=[Depends(require_permission(WRITE))])
def send_report(item_id: int, db: Session = Depends(get_db)):
    return {"data": InspectionReportService.send(db, item_id)}


add_crud_routes(router, InspectionReportService, read=READ, write=WRITE,
                out=InspectionReportOut, create=InspectionReportCreate,
                update=InspectionReportUpdate)
