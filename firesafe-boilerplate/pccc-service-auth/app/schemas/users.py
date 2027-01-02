from typing import Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field

Status = Literal["ACTIVE", "INACTIVE", "LOCKED"]


class UserBase(BaseModel):
    full_name: str = Field(min_length=1, max_length=255)
    email: Optional[str] = Field(None, max_length=255, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    phone: Optional[str] = Field(None, max_length=20)
    id_number: Optional[str] = Field(None, max_length=20)
    unit_id: Optional[UUID] = None
    status: Status = "ACTIVE"


class UserCreate(UserBase):
    username: str = Field(min_length=3, max_length=100, pattern=r"^[A-Za-z0-9_.-]+$")
    password: str = Field(min_length=8, max_length=72)  # bcrypt chỉ dùng 72 byte đầu


class AssignRole(BaseModel):
    role_code: str = Field(min_length=1)
    scope_type: Optional[Literal["UNIT", "FACILITY"]] = None
    scope_id: Optional[str] = Field(None, max_length=50)  # UNIT: UUID của đơn vị; FACILITY: mã số bên service facility
