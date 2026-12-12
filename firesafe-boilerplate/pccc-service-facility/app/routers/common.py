"""Thành phần dùng chung của router: tham số phân trang và các route CRUD chuẩn."""
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.auth import Actor, require_permission
from app.database import get_db
from app.errors import ForbiddenError
from app.schemas.common import Deleted, Envelope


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

    def run(self, service, db: Session, actor=None, trash=False, **filters):
        return service.get_list(
            db, page=self.page, limit=self.limit, q=self.q, sort=self.sort,
            filters=filters, actor=actor, trash=trash,
        )


def trash_mode(only_deleted: bool, actor: Actor, restore_permission: str) -> bool:
    """`?only_deleted=true` (xem thùng rác) cần quyền khôi phục."""
    if only_deleted and not actor.can(restore_permission):
        raise ForbiddenError(f"Thiếu quyền {restore_permission}")
    return only_deleted


def add_crud_routes(router: APIRouter, service, *, read: str, write: str, delete: str,
                    out, create, update, detail=None, restore: str = None):
    """Thêm GET chi tiết, POST, PUT, PATCH, DELETE (và POST /{id}/restore nếu có `restore`).
    GET danh sách viết riêng ở từng router để Swagger hiện đúng các tham số lọc.
    Mỗi route nhận Actor (người gọi) từ token để service lọc theo quyền xem và ghi nhật ký."""

    def get_one(item_id: int, db: Session = Depends(get_db),
                actor: Actor = Depends(require_permission(read))):
        return {"data": service.get_by_id(db, item_id, actor)}

    def create_one(body: create, db: Session = Depends(get_db),
                   actor: Actor = Depends(require_permission(write))):
        return {"data": service.create(db, body.model_dump(), actor)}

    def update_one(item_id: int, body: update, db: Session = Depends(get_db),
                   actor: Actor = Depends(require_permission(write))):
        return {"data": service.update(db, item_id, body.model_dump(exclude_unset=True), actor)}

    def patch_one(item_id: int, body: update, db: Session = Depends(get_db),
                  actor: Actor = Depends(require_permission(write))):
        return {"data": service.update(db, item_id, body.model_dump(exclude_unset=True), actor)}

    def delete_one(item_id: int, db: Session = Depends(get_db),
                   actor: Actor = Depends(require_permission(delete))):
        return {"data": service.delete(db, item_id, actor)}

    router.add_api_route("/{item_id}", get_one, methods=["GET"], summary="Xem chi tiết",
                         response_model=Envelope[detail or out])
    router.add_api_route("", create_one, methods=["POST"], status_code=201, summary="Tạo mới",
                         response_model=Envelope[out])
    router.add_api_route("/{item_id}", update_one, methods=["PUT"], summary="Cập nhật",
                         response_model=Envelope[out])
    router.add_api_route("/{item_id}", patch_one, methods=["PATCH"], summary="Cập nhật một phần",
                         response_model=Envelope[out])
    router.add_api_route("/{item_id}", delete_one, methods=["DELETE"],
                         summary="Xóa mềm (khôi phục được)" if restore else "Xóa",
                         response_model=Envelope[Deleted])

    if restore:
        def restore_one(item_id: int, db: Session = Depends(get_db),
                        actor: Actor = Depends(require_permission(restore))):
            return {"data": service.restore(db, item_id, actor)}

        router.add_api_route("/{item_id}/restore", restore_one, methods=["POST"],
                             summary="Khôi phục từ thùng rác", response_model=Envelope[out])
