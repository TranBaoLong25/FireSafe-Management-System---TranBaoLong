from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.alerts import DueMaintenanceOut
from app.schemas.common import EquipmentStatus, Page
from app.services.due_service import DueService

READ = "equipment:read"

# Cùng tiền tố /equipment với router thiết bị. Router này PHẢI được include trước router
# thiết bị (xem routers/__init__.py), nếu không "due-maintenance" bị hiểu là {item_id}.
router = APIRouter(prefix="/equipment", tags=["Thiết bị"])


@router.get(
    "/due-maintenance", response_model=Page[DueMaintenanceOut],
    summary="Danh sách thiết bị quá hạn hoặc sắp tới hạn bảo dưỡng (UC04)",
    description=(
        "Trả về thiết bị có ngày bảo dưỡng kế tiếp nhỏ hơn hoặc bằng hôm nay + `days`, "
        "sắp theo ngày tăng dần. `days_left` âm nghĩa là đã quá hạn bấy nhiêu ngày. "
        "Thiết bị chưa có ngày bảo dưỡng kế tiếp không nằm trong danh sách."
    ),
    dependencies=[Depends(require_permission(READ))],
)
def list_due_maintenance(
    days: int = Query(30, ge=0, le=365, description="Số ngày tới cần xem (0 = chỉ tới hạn hôm nay)"),
    include_overdue: bool = Query(True, description="Có kèm thiết bị đã quá hạn không"),
    facility_id: Optional[int] = None,
    status: Optional[EquipmentStatus] = None,
    page: int = Query(1, ge=1, description="Trang"),
    limit: int = Query(20, ge=1, le=100, description="Số dòng mỗi trang (tối đa 100)"),
    db: Session = Depends(get_db),
):
    rows, total = DueService.list_maintenance_due(
        db, today=date.today(), days=days, include_overdue=include_overdue,
        facility_id=facility_id, status=status, page=page, limit=limit)
    return {
        "data": rows,
        "meta": {"page": page, "limit": limit, "total": total,
                 "total_pages": (total + limit - 1) // limit},
    }
