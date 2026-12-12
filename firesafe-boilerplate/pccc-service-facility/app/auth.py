"""Xác thực JWT và kiểm tra quyền (RBAC).

Service KHÔNG gọi pccc-service-auth mỗi request: chỉ kiểm tra chữ ký token bằng
JWT_SECRET dùng chung. Claim dùng: `sub` (id người dùng), `roles`, `permissions`.

GIẢ ĐỊNH cần kiểm tra lại với pccc-service-auth: tên claim và tên vai trò chủ cơ sở
(mặc định REPRESENTATIVE, đổi bằng biến OWNER_ROLES). Chỉ cần sửa các hàm `_..._of`.
"""
from dataclasses import dataclass
from typing import Optional

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import jwt_secret, scoped_roles
from app.errors import ForbiddenError, UnauthorizedError

# Khai báo scheme để Swagger hiện nút "Authorize"
bearer_scheme = HTTPBearer(auto_error=False, bearerFormat="JWT", description="Dán access token")


@dataclass(frozen=True)
class Actor:
    """Người đang gọi API (lấy từ token)."""
    user_id: Optional[int]
    roles: frozenset
    permissions: frozenset
    # True: chủ cơ sở, chỉ được thấy dữ liệu của cơ sở mình
    scoped: bool = False

    def can(self, permission: str) -> bool:
        return permission in self.permissions


def _permissions_of(payload: dict) -> set:
    return set(payload.get("permissions") or [])


def _roles_of(payload: dict) -> set:
    roles = payload.get("roles") or payload.get("role") or []
    if isinstance(roles, str):
        roles = [roles]
    return {str(r).upper() for r in roles}


def _user_id_of(payload: dict) -> Optional[int]:
    try:
        return int(payload.get("sub"))
    except (TypeError, ValueError):
        return None


def actor_from_payload(payload: dict) -> Actor:
    roles = _roles_of(payload)
    # Chỉ khi MỌI vai trò đều là vai trò chủ cơ sở mới bị giới hạn phạm vi
    scoped = bool(roles) and roles <= scoped_roles()
    return Actor(_user_id_of(payload), frozenset(roles), frozenset(_permissions_of(payload)), scoped)


def require_permission(permission: str):
    """Tạo dependency: yêu cầu đăng nhập và có quyền `permission`. Trả về Actor."""

    def dependency(
        credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    ) -> Actor:
        if credentials is None:
            raise UnauthorizedError("Thiếu access token")
        try:
            payload = jwt.decode(credentials.credentials, jwt_secret(), algorithms=["HS256"])
        except jwt.ExpiredSignatureError:
            raise UnauthorizedError("Access token đã hết hạn")
        except jwt.InvalidTokenError:
            raise UnauthorizedError("Access token không hợp lệ")
        actor = actor_from_payload(payload)
        if not actor.can(permission):
            raise ForbiddenError(f"Thiếu quyền {permission}")
        return actor

    return dependency
