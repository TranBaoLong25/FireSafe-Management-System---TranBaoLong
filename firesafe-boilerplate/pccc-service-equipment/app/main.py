"""pccc-service-equipment – FastAPI.

Chạy:  uvicorn app.main:create_app --factory --port 3003 --env-file .env
Swagger: http://localhost:3003/docs
"""
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.orm import sessionmaker

from app import models  # noqa: F401  (đăng ký các model vào metadata)
from app.config import auto_create_tables, database_url, jwt_secret
from app.database import Base, make_engine
from app.errors import register_error_handlers
from app.jobs.alerts import start_scheduler
from app.jobs.notification_retry import start_retry_worker
from app.routers import api_router

API_PREFIX = "/api/v1"


def create_app() -> FastAPI:
    jwt_secret()  # báo lỗi sớm nếu thiếu JWT_SECRET

    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    engine = make_engine(database_url())

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        # Tác vụ cảnh báo định kỳ: chỉ chạy khi ALERT_JOB_ENABLED=true (mặc định tắt)
        scheduler = start_scheduler(application.state.session_factory)
        # Gửi lại email lỗi tạm (UC10.09): bật mặc định, tắt bằng NOTIFY_RETRY_ENABLED=false
        retry_worker = start_retry_worker(application.state.session_factory)
        try:
            yield
        finally:
            if scheduler is not None:
                scheduler.stop()
            if retry_worker is not None:
                retry_worker.stop()

    app = FastAPI(
        title="pccc-service-equipment",
        version="1.3.0",
        description=("Quản lý thiết bị, bảo dưỡng, kiểm định, điều kiện an toàn và nguồn nước PCCC (UC04); "
                     "gửi email thông báo dùng chung (UC10.09)."),
        lifespan=lifespan,
    )
    app.state.engine = engine
    app.state.session_factory = sessionmaker(bind=engine)

    register_error_handlers(app)
    app.include_router(api_router, prefix=API_PREFIX)

    @app.get("/health", tags=["Hệ thống"], summary="Kiểm tra service còn sống")
    def health():
        return {"status": "ok", "service": "pccc-service-equipment"}

    # Dev: tự tạo bảng. Production nên dùng migration và đặt AUTO_CREATE_TABLES=false.
    if auto_create_tables():
        Base.metadata.create_all(engine)

    return app
