import uuid
from copy import copy
from datetime import date, datetime
from decimal import Decimal
from typing import Callable, Optional

from fastapi import APIRouter, Depends, Query, Request, Response
from pydantic import BaseModel, create_model
from sqlalchemy import delete, func, insert, select, update

from .db import Database
from .errors import AppError
from .security import Auth

OPS = ("list", "get", "create", "update", "delete")


def partial_model(model: type[BaseModel]) -> type[BaseModel]:
    """Bản 'sửa' của schema: mọi trường không bắt buộc, giữ nguyên ràng buộc (ge, max_length...)."""
    fields = {}
    for name, f in model.model_fields.items():
        fi = copy(f)
        fi.default, fi.default_factory = None, None
        fields[name] = (Optional[f.annotation], fi)
    return create_model(f"{model.__name__}Update", **fields)


def coerce(col, raw: str, err: AppError):
    """Chuyển chuỗi trên URL sang đúng kiểu cột (uuid, số, ngày, đúng/sai)."""
    try:
        pt = col.type.python_type
    except NotImplementedError:
        return raw
    try:
        if pt is bool:
            v = raw.lower()
            if v not in ("true", "false", "1", "0"):
                raise ValueError
            return v in ("true", "1")
        if pt is uuid.UUID:
            return uuid.UUID(raw)
        if pt is datetime:
            return datetime.fromisoformat(raw)
        if pt is date:
            return date.fromisoformat(raw)
        if pt in (int, float, Decimal):
            return pt(raw)
        return raw
    except (ValueError, ArithmeticError):
        raise err


def crud_router(db: Database, auth: Auth, *, path: str, table: str, perm: str,
                create: type[BaseModel], update_model: type[BaseModel] | None = None,
                filterable: tuple[str, ...] = (), order_by: tuple[str, ...] = (),
                scope: tuple[str, ...] = (), only: tuple[str, ...] = OPS,
                after_create: Callable | None = None, hide: tuple[str, ...] = (),
                tags: list[str] | None = None) -> APIRouter:
    """Sinh 5 API thêm / xem / sửa / xóa cho 1 bảng.

    path       : "/violations", hoặc route lồng "/violations/{violation_id}/penalties"
    perm       : phân quyền theo "<perm>:read" (xem) và "<perm>:write" (thêm, sửa, xóa)
    filterable : cột cho phép lọc bằng ?cot=giatri
    order_by   : thứ tự sắp xếp, "-" phía trước là giảm dần ("-created_at")
    scope      : tham số trên đường dẫn ép vào cột cùng tên (route lồng)
    after_create(conn, row): chạy trong cùng transaction sau khi thêm (vd đổi trạng thái bản ghi cha)
    hide       : cột không bao giờ trả ra API (vd "password_hash")
    """
    r = APIRouter(tags=tags or [table])
    update_model = update_model or partial_model(create)
    can_read, can_write = auth.require(f"{perm}:read"), auth.require(f"{perm}:write")
    item = path + "/{item_id}"

    def t():
        return db.table(table)

    def out():
        return [c for c in t().c if c.name not in hide]

    def id_col():
        return list(t().primary_key.columns)[0]

    def scoped(request: Request) -> dict:
        bad = AppError.not_found()
        return {k: coerce(t().c[k], request.path_params[k], bad) for k in scope}

    def by_id(request: Request, item_id: str):
        tbl = t()
        conds = [id_col() == coerce(id_col(), item_id, AppError.not_found())]
        return conds + [tbl.c[k] == v for k, v in scoped(request).items()]

    def order():
        tbl = t()
        cols = [tbl.c[o.lstrip("-")].desc() if o.startswith("-") else tbl.c[o] for o in order_by]
        return cols or [id_col()]

    if "list" in only:
        @r.get(path, name=f"{table}_list", summary=f"Danh sách {table} (phân trang, lọc)")
        def list_(request: Request, page: int = Query(1, ge=1), limit: int = Query(20, ge=1, le=100),
                  c=Depends(db.conn), _=Depends(can_read)):
            tbl = t()
            bad = AppError.bad_request("Giá trị lọc không hợp lệ")
            conds = [tbl.c[k] == coerce(tbl.c[k], v, bad) for k, v in request.query_params.items() if k in filterable]
            conds += [tbl.c[k] == v for k, v in scoped(request).items()]
            total = c.execute(select(func.count()).select_from(tbl).where(*conds)).scalar_one()
            rows = c.execute(select(*out()).where(*conds).order_by(*order())
                             .limit(limit).offset((page - 1) * limit)).mappings().all()
            return {"data": [dict(x) for x in rows], "meta": {"page": page, "limit": limit, "total": total}}

    if "get" in only:
        @r.get(item, name=f"{table}_get", summary=f"Xem 1 {table}")
        def get_(request: Request, item_id: str, c=Depends(db.conn), _=Depends(can_read)):
            row = c.execute(select(*out()).where(*by_id(request, item_id))).mappings().first()
            if row is None:
                raise AppError.not_found()
            return {"data": dict(row)}

    if "create" in only:
        @r.post(path, status_code=201, name=f"{table}_create", summary=f"Thêm {table}")
        def create_(request: Request, body: create, c=Depends(db.conn), _=Depends(can_write)):
            data = {**body.model_dump(exclude_unset=True), **scoped(request)}
            row = dict(c.execute(insert(t()).values(**data).returning(*out())).mappings().one())
            if after_create:
                after_create(c, row)
            return {"data": row}

    if "update" in only:
        @r.put(item, name=f"{table}_update", summary=f"Sửa {table} (chỉ gửi trường cần sửa)")
        def update_(request: Request, item_id: str, body: update_model, c=Depends(db.conn), _=Depends(can_write)):
            data = body.model_dump(exclude_unset=True)
            if not data:
                raise AppError.bad_request("Không có dữ liệu để cập nhật")
            row = c.execute(update(t()).where(*by_id(request, item_id)).values(**data)
                            .returning(*out())).mappings().first()
            if row is None:
                raise AppError.not_found()
            return {"data": dict(row)}

    if "delete" in only:
        @r.delete(item, status_code=204, name=f"{table}_delete", summary=f"Xóa {table}")
        def delete_(request: Request, item_id: str, c=Depends(db.conn), _=Depends(can_write)):
            row = c.execute(delete(t()).where(*by_id(request, item_id)).returning(id_col())).first()
            if row is None:
                raise AppError.not_found()
            return Response(status_code=204)

    return r
