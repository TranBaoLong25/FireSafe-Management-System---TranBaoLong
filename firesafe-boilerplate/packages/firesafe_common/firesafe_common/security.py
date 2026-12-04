from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .errors import AppError

ALGORITHM = "HS256"


@dataclass
class CurrentUser:
    id: str
    username: str = ""
    roles: list[str] = field(default_factory=list)
    permissions: list[str] = field(default_factory=list)

    @property
    def is_admin(self) -> bool:
        return "ADMIN" in self.roles


def make_token(secret: str, *, sub="00000000-0000-0000-0000-000000000001", username="test",
               roles=("ADMIN",), permissions=(), minutes=60) -> str:
    """Tạo access token. Service auth dùng khi đăng nhập; các service khác dùng trong test."""
    payload = {"sub": sub, "username": username, "roles": list(roles), "permissions": list(permissions),
               "exp": datetime.now(timezone.utc) + timedelta(minutes=minutes)}
    return jwt.encode(payload, secret, algorithm=ALGORITHM)


class Auth:
    """Xác thực JWT và phân quyền theo vai trò (RBAC). Quy ước quyền: <module>:read | <module>:write."""

    def __init__(self, secret: str):
        self.secret = secret
        bearer = HTTPBearer(auto_error=False)

        def user(cred: HTTPAuthorizationCredentials | None = Depends(bearer)) -> CurrentUser:
            if cred is None:
                raise AppError.unauthorized()
            try:
                p = jwt.decode(cred.credentials, self.secret, algorithms=[ALGORITHM])
            except jwt.PyJWTError:
                raise AppError.unauthorized("Token không hợp lệ hoặc đã hết hạn")
            return CurrentUser(id=p.get("sub", ""), username=p.get("username", ""),
                               roles=p.get("roles", []), permissions=p.get("permissions", []))

        self.user = user

    def require(self, *perms: str):
        """Dependency: cho qua nếu là ADMIN hoặc có ÍT NHẤT 1 quyền trong danh sách."""

        def check(u: CurrentUser = Depends(self.user)) -> CurrentUser:
            if u.is_admin or any(p in u.permissions for p in perms):
                return u
            raise AppError.forbidden()

        return check
