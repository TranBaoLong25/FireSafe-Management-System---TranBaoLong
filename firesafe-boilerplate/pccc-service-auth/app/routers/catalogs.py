from uuid import UUID

from fastapi import APIRouter, Depends
from firesafe_common import AppError, crud_router
from sqlalchemy import text

from app.core.database import db
from app.core.deps import auth
from app.schemas.catalogs import CatalogIn

TAGS = ["UC01.06 danh mục dùng chung"]
router = APIRouter()
# Không có API xóa: danh mục đã dùng thì chỉ ngừng sử dụng để dữ liệu cũ vẫn tra được
router.include_router(crud_router(
    db, auth, path="/catalogs", table="catalogs", perm="catalog", create=CatalogIn,
    only=("list", "get", "create", "update"), filterable=("catalog_type", "parent_id", "is_active", "code"),
    order_by=("catalog_type", "sort_order", "code"), tags=TAGS))


def _set_active(c, catalog_id: UUID, active: bool) -> dict:
    row = c.execute(text("UPDATE catalogs SET is_active = :a WHERE catalog_id = :id RETURNING *"),
                    {"a": active, "id": catalog_id}).mappings().first()
    if row is None:
        raise AppError.not_found()
    return {"data": dict(row)}


@router.post("/catalogs/{catalog_id}/deactivate", tags=TAGS, summary="Ngừng sử dụng (thay cho xóa)")
def deactivate(catalog_id: UUID, c=Depends(db.conn), _=Depends(auth.require("catalog:write"))):
    return _set_active(c, catalog_id, False)


@router.post("/catalogs/{catalog_id}/activate", tags=TAGS, summary="Dùng lại")
def activate(catalog_id: UUID, c=Depends(db.conn), _=Depends(auth.require("catalog:write"))):
    return _set_active(c, catalog_id, True)
