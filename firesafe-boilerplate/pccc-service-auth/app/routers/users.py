from uuid import UUID

from fastapi import APIRouter, Depends, Response
from firesafe_common import crud_router

from app.core.database import db
from app.core.deps import auth
from app.schemas.users import AssignRole, UserBase, UserCreate
from app.services import users as svc

TAGS = ["UC01 người dùng"]
router = APIRouter()
can_read, can_write = auth.require("user:read"), auth.require("user:write")

# Xem, sửa, xóa dùng code chung; KHÔNG BAO GIỜ trả password_hash. Thêm mới riêng vì phải mã hóa mật khẩu.
router.include_router(crud_router(
    db, auth, path="/users", table="users", perm="user", create=UserBase, only=("list", "get", "update", "delete"),
    filterable=("unit_id", "status", "username"), order_by=("username",), hide=("password_hash",), tags=TAGS))


@router.post("/users", status_code=201, tags=TAGS, summary="Thêm người dùng (mật khẩu được mã hóa bcrypt)")
def create(body: UserCreate, c=Depends(db.conn), u=Depends(can_write)):
    return {"data": svc.create(c, body, u)}


@router.post("/users/{user_id}/unlock", tags=TAGS, summary="Mở khóa tài khoản, đếm sai về 0")
def unlock(user_id: UUID, c=Depends(db.conn), u=Depends(can_write)):
    return {"data": svc.unlock(c, user_id, u)}


@router.get("/users/{user_id}/roles", tags=TAGS, summary="Vai trò của người dùng")
def roles(user_id: UUID, c=Depends(db.conn), _=Depends(can_read)):
    return {"data": svc.roles_of(c, user_id)}


@router.post("/users/{user_id}/roles", status_code=201, tags=TAGS, summary="Gán vai trò (có thể giới hạn theo đơn vị / cơ sở)")
def assign(user_id: UUID, body: AssignRole, c=Depends(db.conn), u=Depends(auth.require("role:write"))):
    return {"data": svc.assign_role(c, user_id, body, u)}


@router.delete("/users/{user_id}/roles/{user_role_id}", status_code=204, tags=TAGS, summary="Bỏ vai trò")
def revoke(user_id: UUID, user_role_id: UUID, c=Depends(db.conn), u=Depends(auth.require("role:write"))):
    svc.remove_role(c, user_id, user_role_id, u)
    return Response(status_code=204)
