from pydantic_settings import BaseSettings, SettingsConfigDict


class ServiceSettings(BaseSettings):
    """Cấu hình đọc từ biến môi trường / file .env (không ghi mật khẩu, khóa bí mật vào code)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    jwt_secret: str
