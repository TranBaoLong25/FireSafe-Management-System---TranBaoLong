"""Đọc cấu hình từ biến môi trường (đọc lúc gọi, không cache, để test đổi được)."""
import os

from sqlalchemy.engine import URL


def database_url() -> str:
    url = os.getenv("DATABASE_URL")
    if url:
        return url
    password = os.getenv("DB_PASSWORD")
    if not password:
        raise RuntimeError("Thiếu biến môi trường DB_PASSWORD (hoặc DATABASE_URL)")
    return URL.create(
        "postgresql+psycopg2",
        username=os.getenv("DB_USER", "postgres"),
        password=password,  # URL.create tự mã hóa ký tự đặc biệt
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME", "pccc_inspection"),
    ).render_as_string(hide_password=False)


def jwt_secret() -> str:
    secret = os.getenv("JWT_SECRET")
    if not secret:
        raise RuntimeError("Thiếu biến môi trường JWT_SECRET (dùng chung với pccc-service-auth)")
    return secret


def auto_create_tables() -> bool:
    return os.getenv("AUTO_CREATE_TABLES", "true").lower() == "true"
