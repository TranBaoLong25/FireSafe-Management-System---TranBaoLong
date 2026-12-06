"""Thành phần dùng chung của router: tham số phân trang và 4 route CRUD chuẩn."""
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.common import Deleted, Envelope, InspectionStatus, OverallResult


class ListParams:
    """Tham số chung của mọi API danh sách."""

    def __init__(
        self,
        page: int = Query(1, ge=1, description="Trang"),
        limit: int = Query(20, ge=1, le=100, description="Số dòng mỗi trang (tối đa 100)"),
        q: Optional[str] = Query(None, description="Tìm gần đúng"),
        sort: Optional[str] = Query(None, description="Sắp xếp, vd: -created_at,code"),
    ):
        self.page, self.limit, self.q, self.sort = page, limit, q, sort

    def run(self, service, db: Session, **filters):
        return service.get_list(
            db, page=self.page, limit=self.limit, q=self.q, sort=self.sort, filters=filters
        )


class ParentFilters:
    """Lọc theo bảng cha `inspections` (cho phiếu tự kiểm tra và cuộc kiểm tra Công an)."""

    def __init__(
        self,
        facility_id: Optional[int] = None,
        status: Optional[InspectionStatus] = None,
        overall_result: Optional[OverallResult] = None,
        inspection_date_from: Optional[date] = None,
        inspection_date_to: Optional[date] = None,
    ):
        self.values = {
            "facility_id": facility_id,
            "status": status,
            "overall_result": overall_result,
            "inspection_date_from": inspection_date_from,
            "inspection_date_to": inspection_date_to,
        }


def add_crud_routes(router: APIRouter, service, *, read: str, write: str,
                    out, create, update, detail=None):
    """Thêm GET chi tiết, POST, PUT, PATCH, DELETE. (GET danh sách viết riêng ở
    từng router để Swagger hiện đúng các tham số lọc.)"""
    read_dep = [Depends(require_permission(read))]
    write_dep = [Depends(require_permission(write))]

    def get_one(item_id: int, db: Session = Depends(get_db)):
        return {"data": service.get_by_id(db, item_id)}

    def create_one(body: create, db: Session = Depends(get_db)):
        return {"data": service.create(db, body.model_dump())}

    def update_one(item_id: int, body: update, db: Session = Depends(get_db)):
        return {"data": service.update(db, item_id, body.model_dump(exclude_unset=True))}

    def patch_one(item_id: int, body: update, db: Session = Depends(get_db)):
        return {"data": service.update(db, item_id, body.model_dump(exclude_unset=True))}

    def delete_one(item_id: int, db: Session = Depends(get_db)):
        return {"data": service.delete(db, item_id)}

    router.add_api_route("/{item_id}", get_one, methods=["GET"], summary="Xem chi tiết",
                         response_model=Envelope[detail or out], dependencies=read_dep)
    router.add_api_route("", create_one, methods=["POST"], status_code=201, summary="Tạo mới",
                         response_model=Envelope[out], dependencies=write_dep)
    router.add_api_route("/{item_id}", update_one, methods=["PUT"], summary="Cập nhật",
                         response_model=Envelope[out], dependencies=write_dep)
    router.add_api_route("/{item_id}", patch_one, methods=["PATCH"], summary="Cập nhật một phần",
                         response_model=Envelope[out], dependencies=write_dep)
    router.add_api_route("/{item_id}", delete_one, methods=["DELETE"], summary="Xóa",
                         response_model=Envelope[Deleted], dependencies=write_dep)
