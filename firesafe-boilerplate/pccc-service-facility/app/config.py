"""Đọc cấu hình từ biến môi trường (đọc lúc gọi, không cache, để test đổi được)."""
import os
from pathlib import Path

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
        database=os.getenv("DB_NAME", "pccc_facility"),
    ).render_as_string(hide_password=False)


def jwt_secret() -> str:
    secret = os.getenv("JWT_SECRET")
    if not secret:
        raise RuntimeError("Thiếu biến môi trường JWT_SECRET (dùng chung với pccc-service-auth)")
    return secret


def auto_create_tables() -> bool:
    return os.getenv("AUTO_CREATE_TABLES", "true").lower() == "true"


def scoped_roles() -> set:
    """Vai trò chỉ được thấy cơ sở của chính mình (chủ cơ sở). Mặc định REPRESENTATIVE."""
    raw = os.getenv("OWNER_ROLES", "REPRESENTATIVE")
    return {r.strip().upper() for r in raw.split(",") if r.strip()}


def upload_dir() -> Path:
    """Thư mục lưu file tải lên (mount volume khi chạy Docker)."""
    return Path(os.getenv("UPLOAD_DIR", "uploads"))


def max_upload_bytes() -> int:
    return int(os.getenv("MAX_UPLOAD_MB", "20")) * 1024 * 1024
