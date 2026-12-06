"""pccc-service-inspection – FastAPI.

Chạy:  uvicorn app.main:create_app --factory --port 3004 --env-file .env
Swagger: http://localhost:3004/docs
"""
import logging
import os

from fastapi import FastAPI
from sqlalchemy.orm import sessionmaker

from app import models  # noqa: F401  (đăng ký 10 model vào metadata)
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
        title="pccc-service-inspection",
        version="1.1.0",
        description="Quản lý tự kiểm tra, kế hoạch kiểm tra, cuộc kiểm tra và biên bản (UC05, UC06).",
    )
    app.state.engine = engine
    app.state.session_factory = sessionmaker(bind=engine)

    register_error_handlers(app)
    app.include_router(api_router, prefix=API_PREFIX)

    @app.get("/health", tags=["Hệ thống"], summary="Kiểm tra service còn sống")
    def health():
        return {"status": "ok", "service": "pccc-service-inspection"}

    # Dev: tự tạo bảng. Production nên dùng migration và đặt AUTO_CREATE_TABLES=false.
    if auto_create_tables():
        Base.metadata.create_all(engine)

    return app
