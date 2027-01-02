from pydantic import BaseModel, Field


class SystemConfig(BaseModel):
    """Giới hạn khớp với CHECK của bảng system_config."""
    max_failed_logins: int = Field(ge=3, le=20, description="Nhập sai mật khẩu quá số lần này thì khóa")
    lock_minutes: int = Field(ge=1, le=1440, description="Thời gian khóa tài khoản (phút)")
    idle_minutes: int = Field(ge=1, le=480, description="Tự đăng xuất khi không thao tác (phút)")
