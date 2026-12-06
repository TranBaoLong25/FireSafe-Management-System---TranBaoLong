from typing import Optional

from pydantic import BaseModel, Field


class RoleIn(BaseModel):
    code: str = Field(min_length=1, max_length=50, pattern=r"^[A-Z0-9_]+$")
    name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None


class RolePermissions(BaseModel):
    """Danh sách mã quyền của vai trò, thay toàn bộ quyền cũ."""
    permission_codes: list[str]
