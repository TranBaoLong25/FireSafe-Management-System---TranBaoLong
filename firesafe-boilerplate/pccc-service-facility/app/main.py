"""pccc-service-facility – FastAPI.

Chạy:  uvicorn app.main:create_app --factory --port 3001 --env-file .env
Swagger: http://localhost:3001/docs
"""
import logging
import os

from fastapi import FastAPI
from sqlalchemy.orm import sessionmaker

from app import models  # noqa: F401  (đăng ký 11 model vào metadata)
from app.config import auto_create_tables, database_url, jwt_secret
from app.database import Base, make_engine
from app.errors import register_error_handlers
from app.routers import api_router

API_PREFIX = "/api/v1"


def create_app() -> FastAPI:
    jwt_secret()  # báo lỗi sớm nếu thiếu JWT_SECRET

    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    engine = make_engine(database_url())
    app = FastAPI(
        title="pccc-service-facility",
        version="1.1.0",
        description="Quản lý cơ sở, chủ sở hữu, người liên hệ, hồ sơ PCCC, tài liệu (nhiều phiên bản, tải file), phương án chữa cháy, xóa mềm và nhật ký thay đổi (UC02, UC03).",
    )
    app.state.engine = engine
    app.state.session_factory = sessionmaker(bind=engine)

    register_error_handlers(app)
    app.include_router(api_router, prefix=API_PREFIX)

    @app.get("/health", tags=["Hệ thống"], summary="Kiểm tra service còn sống")
    def health():
        return {"status": "ok", "service": "pccc-service-facility"}

    # Dev: tự tạo bảng. Production nên dùng migration và đặt AUTO_CREATE_TABLES=false.
    if auto_create_tables():
        Base.metadata.create_all(engine)

    return app
