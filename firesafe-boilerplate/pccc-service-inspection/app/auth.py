"""Xác thực JWT và kiểm tra quyền (RBAC).

Service KHÔNG gọi pccc-service-auth mỗi request: chỉ kiểm tra chữ ký token bằng
JWT_SECRET dùng chung. Quyền lấy từ claim `permissions` (vd "inspection:write").

GIẢ ĐỊNH cần kiểm tra lại: token do auth cấp có claim `permissions` (list chuỗi).
Nếu tên claim khác, chỉ cần sửa hàm `_permissions_of`.
"""
from typing import Optional

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import jwt_secret
from app.errors import ForbiddenError, UnauthorizedError

# Khai báo scheme để Swagger hiện nút "Authorize"
bearer_scheme = HTTPBearer(auto_error=False, bearerFormat="JWT", description="Dán access token")


def _permissions_of(payload: dict) -> set:
    return set(payload.get("permissions") or [])


def user_id_of(payload: dict) -> Optional[int]:
    """Id người dùng lấy từ claim `sub` của token (None nếu không phải số)."""
    try:
        return int(payload.get("sub"))
    except (TypeError, ValueError):
        return None


def require_permission(permission: str):
    """Tạo dependency: yêu cầu đăng nhập và có quyền `permission`."""

    def dependency(
        credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    ) -> dict:
        if credentials is None:
            raise UnauthorizedError("Thiếu access token")
        try:
            payload = jwt.decode(credentials.credentials, jwt_secret(), algorithms=["HS256"])
        except jwt.ExpiredSignatureError:
            raise UnauthorizedError("Access token đã hết hạn")
        except jwt.InvalidTokenError:
            raise UnauthorizedError("Access token không hợp lệ")
        if permission not in _permissions_of(payload):
            raise ForbiddenError(f"Thiếu quyền {permission}")
        return payload

    return dependency
