"""Thành phần dùng chung của router: tham số phân trang và các route CRUD chuẩn."""
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.common import Deleted, Envelope

ALL_ACTIONS = ("get", "create", "update", "delete")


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


def add_crud_routes(router: APIRouter, service, *, read: str, write: str, out,
                    create=None, update=None, detail=None, actions=ALL_ACTIONS):
    """Thêm các route chuẩn theo `actions`:
      get    -> GET /{id}
      create -> POST
      update -> PUT /{id} và PATCH /{id}
      delete -> DELETE /{id}
    Route nào không có trong `actions` thì không tồn tại (gọi vào sẽ trả 405).
    GET danh sách viết riêng ở từng router để Swagger hiện đúng các tham số lọc."""
    read_dep = [Depends(require_permission(read))]
    write_dep = [Depends(require_permission(write))]

    if "get" in actions:
        def get_one(item_id: int, db: Session = Depends(get_db)):
            return {"data": service.get_by_id(db, item_id)}

        router.add_api_route("/{item_id}", get_one, methods=["GET"], summary="Xem chi tiết",
                             response_model=Envelope[detail or out], dependencies=read_dep)

    if "create" in actions:
        def create_one(body: create, db: Session = Depends(get_db)):
            return {"data": service.create(db, body.model_dump())}

        router.add_api_route("", create_one, methods=["POST"], status_code=201,
                             summary="Tạo mới", response_model=Envelope[out],
                             dependencies=write_dep)

    if "update" in actions:
        def update_one(item_id: int, body: update, db: Session = Depends(get_db)):
            return {"data": service.update(db, item_id, body.model_dump(exclude_unset=True))}

        def patch_one(item_id: int, body: update, db: Session = Depends(get_db)):
            return {"data": service.update(db, item_id, body.model_dump(exclude_unset=True))}

        router.add_api_route("/{item_id}", update_one, methods=["PUT"], summary="Cập nhật",
                             response_model=Envelope[out], dependencies=write_dep)
        router.add_api_route("/{item_id}", patch_one, methods=["PATCH"],
                             summary="Cập nhật một phần", response_model=Envelope[out],
                             dependencies=write_dep)

    if "delete" in actions:
        def delete_one(item_id: int, db: Session = Depends(get_db)):
            return {"data": service.delete(db, item_id)}

        router.add_api_route("/{item_id}", delete_one, methods=["DELETE"], summary="Xóa",
                             response_model=Envelope[Deleted], dependencies=write_dep)