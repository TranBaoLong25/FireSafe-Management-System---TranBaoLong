from fastapi import APIRouter, Depends, Query, Request

from app.auth import require_permission
from app.jobs.alerts import run_once
from app.schemas.alerts import JobRunOut
from app.schemas.common import Envelope

router = APIRouter(prefix="/jobs", tags=["Tác vụ định kỳ"])


@router.post(
    "/alerts/run", response_model=Envelope[JobRunOut],
    summary="Chạy ngay tác vụ cảnh báo bảo dưỡng và kiểm định (UC04, UC10)",
    description=(
        "Quét thiết bị tới hạn bảo dưỡng và giấy kiểm định sắp hết hạn như tác vụ định kỳ. "
        "Mặc định `dry_run=true`: chỉ liệt kê và ghi log. Đặt `dry_run=false` để gửi cảnh báo "
        "tới NOTIFICATION_URL (nếu đã cấu hình)."
    ),
    dependencies=[Depends(require_permission("equipment:write"))],
)
def run_alerts(
    request: Request,
    dry_run: bool = Query(True, description="true: chỉ liệt kê, không gửi"),
):
    return {"data": run_once(request.app.state.session_factory, dry_run=dry_run)}
