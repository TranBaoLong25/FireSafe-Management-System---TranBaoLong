from fastapi import Request
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Lớp cơ sở của mọi model."""


def make_engine(url: str):
    kwargs = {"pool_pre_ping": True}
    if url.startswith("sqlite"):
        # FastAPI chạy endpoint đồng bộ trong thread pool
        kwargs["connect_args"] = {"check_same_thread": False}
    return create_engine(url, **kwargs)


def get_db(request: Request):
    """Dependency: một Session cho mỗi request, tự đóng khi xong."""
    session = request.app.state.session_factory()
    try:
        yield session
    finally:
        session.close()
