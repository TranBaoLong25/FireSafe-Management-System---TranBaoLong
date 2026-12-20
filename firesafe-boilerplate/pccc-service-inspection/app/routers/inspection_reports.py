from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission, user_id_of
from app.database import get_db
from app.schemas.actions import FacilityRefuseBody, FacilitySignBody, OfficerSignBody
from app.schemas.common import Envelope, Page, ReportStatus
from app.schemas.details import InspectionReportDetail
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


@router.post("/{item_id}/sign-officer", response_model=Envelope[InspectionReportDetail],
             summary="Cán bộ ký biên bản (DRAFT -> PARTIALLY_SIGNED)")
def sign_officer(
    item_id: int,
    body: Optional[OfficerSignBody] = None,
    db: Session = Depends(get_db),
    user: dict = Depends(require_permission(WRITE)),
):
    data = body.model_dump() if body else {}
    return {"data": InspectionReportService.sign_officer(db, item_id, data, user_id_of(user))}


@router.post("/{item_id}/sign-facility", response_model=Envelope[InspectionReportDetail],
             summary="Đại diện cơ sở ký xác nhận (PARTIALLY_SIGNED -> SIGNED)")
def sign_facility(
    item_id: int,
    body: FacilitySignBody,
    db: Session = Depends(get_db),
    user: dict = Depends(require_permission(WRITE)),
):
    return {"data": InspectionReportService.sign_facility(
        db, item_id, body.model_dump(), user_id_of(user))}


@router.post("/{item_id}/refuse-facility", response_model=Envelope[InspectionReportDetail],
             summary="Cơ sở từ chối ký, bắt buộc có lý do và ảnh (PARTIALLY_SIGNED -> REFUSED)")
def refuse_facility(
    item_id: int,
    body: FacilityRefuseBody,
    db: Session = Depends(get_db),
    user: dict = Depends(require_permission(WRITE)),
):
    return {"data": InspectionReportService.refuse_facility(
        db, item_id, body.model_dump(), user_id_of(user))}


@router.post("/{item_id}/send", response_model=Envelope[InspectionReportDetail],
             summary="Gửi bản sao biên bản cho cơ sở và Manager (SIGNED hoặc REFUSED -> SENT)")
def send_report(
    item_id: int,
    db: Session = Depends(get_db),
    user: dict = Depends(require_permission(WRITE)),
):
    return {"data": InspectionReportService.send(db, item_id, user_id_of(user))}


add_crud_routes(router, InspectionReportService, read=READ, write=WRITE,
                out=InspectionReportOut, create=InspectionReportCreate,
                update=InspectionReportUpdate, detail=InspectionReportDetail)
