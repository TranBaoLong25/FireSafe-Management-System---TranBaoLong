from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.common import Envelope, Page
from app.schemas.notification import (
    EmailSend, NotificationOut, NotificationPurpose, NotificationStatus, RetryRunOut,
)
from app.services.notification_service import NotificationService

from .common import ListParams, add_crud_routes

READ, SEND = "notification:read", "notification:send"
router = APIRouter(prefix="/notifications", tags=["Thông báo (UC10.09)"])


@router.post(
    "/email", status_code=201, response_model=Envelope[list[NotificationOut]],
    summary="Gửi email (dùng chung cho cảnh báo, lịch kiểm tra, biên bản, quên mật khẩu)",
    description=(
        "Mỗi người nhận có một dòng nhật ký riêng. Service thử gửi ngay; lỗi tạm thì để PENDING "
        "và tự gửi lại sau (5, 10, 20... phút, tối đa NOTIFY_MAX_ATTEMPTS lần). "
        "Trạng thái gửi nằm trong từng dòng trả về: `SENT`, `PENDING` hoặc `FAILED`. "
        "Mã 201 nghĩa là đã ghi nhận yêu cầu, không đảm bảo thư đã gửi xong."
    ),
    dependencies=[Depends(require_permission(SEND))],
)
def send_email(body: EmailSend, db: Session = Depends(get_db)):
    return {"data": NotificationService.send_email(
        db, to=body.to, subject=body.subject, body=body.body, purpose=body.purpose,
        source=body.source, reference=body.reference)}


@router.get("", response_model=Page[NotificationOut], summary="Nhật ký gửi thông báo",
            dependencies=[Depends(require_permission(READ))])
def list_notifications(
    params: ListParams = Depends(),
    status: Optional[NotificationStatus] = None,
    purpose: Optional[NotificationPurpose] = None,
    recipient: Optional[str] = None,
    source: Optional[str] = None,
    reference: Optional[str] = None,
    db: Session = Depends(get_db),
):
    return params.run(NotificationService, db, status=status, purpose=purpose,
                      recipient=recipient, source=source, reference=reference)


@router.post("/retry-due", response_model=Envelope[RetryRunOut],
             summary="Gửi lại ngay các thư đã tới giờ hẹn",
             dependencies=[Depends(require_permission(SEND))])
def retry_due(db: Session = Depends(get_db)):
    return {"data": NotificationService.retry_due(db)}


@router.post("/{item_id}/retry", response_model=Envelope[NotificationOut],
             summary="Gửi lại tay một thư chưa gửi được",
             dependencies=[Depends(require_permission(SEND))])
def retry_one(item_id: int, db: Session = Depends(get_db)):
    return {"data": NotificationService.retry_one(db, item_id)}


add_crud_routes(router, NotificationService, read=READ, write=SEND, out=NotificationOut,
                actions=("get",))
