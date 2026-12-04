from fastapi import APIRouter, FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy import text

from .db import Database
from .errors import install_error_handlers


def create_app(*, title: str, db: Database, routers: list[APIRouter], version: str = "0.1.0") -> FastAPI:
    """App FastAPI dùng chung: lỗi thống nhất, /health, mọi API dưới /api/v1. Swagger ở /docs."""
    app = FastAPI(title=title, version=version)
    install_error_handlers(app)

    @app.get("/health", tags=["health"], summary="Kiểm tra service và CSDL còn chạy")
    def health():
        try:
            with db.engine.connect() as c:
                c.execute(text("SELECT 1"))
        except Exception:
            return JSONResponse({"status": "error", "service": title, "db": "down"}, status_code=503)
        return {"status": "ok", "service": title, "db": "up"}

    for r in routers:
        app.include_router(r, prefix="/api/v1")
    return app
