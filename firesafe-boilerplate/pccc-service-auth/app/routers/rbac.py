from uuid import UUID

from fastapi import APIRouter, Depends
from firesafe_common import crud_router

from app.core.database import db
from app.core.deps import auth
from app.schemas.rbac import RoleIn, RolePermissions
from app.services import rbac as svc

TAGS = ["UC01 vai trò và quyền"]
router = APIRouter()
router.include_router(crud_router(db, auth, path="/roles", table="roles", perm="role", create=RoleIn,
                                  order_by=("code",), tags=TAGS))
router.include_router(crud_router(db, auth, path="/permissions", table="permissions", perm="permission",
                                  create=RoleIn, only=("list", "get"), filterable=("module", "action"),
                                  order_by=("module", "action"), tags=TAGS))


@router.get("/roles/{role_id}/permissions", tags=TAGS, summary="Quyền của vai trò")
def get_permissions(role_id: UUID, c=Depends(db.conn), _=Depends(auth.require("role:read"))):
    return {"data": svc.permissions_of(c, role_id)}


@router.put("/roles/{role_id}/permissions", tags=TAGS, summary="Đặt lại toàn bộ quyền của vai trò")
def set_permissions(role_id: UUID, body: RolePermissions, c=Depends(db.conn), u=Depends(auth.require("role:write"))):
    return {"data": svc.set_permissions(c, role_id, body.permission_codes, u)}
