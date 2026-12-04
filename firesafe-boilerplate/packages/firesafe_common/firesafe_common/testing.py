"""Hỗ trợ test các service: tạo lại CSDL test từ db/init/*.sql trước mỗi lần chạy."""
from pathlib import Path

from sqlalchemy import text

from .db import Database


def reset_db(db: Database, init_dir: str | Path) -> None:
    """Xóa sạch schema public rồi chạy lại các file db/init/*.sql theo thứ tự tên (bỏ file *demo*)."""
    with db.engine.begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
        cur = c.connection.dbapi_connection.cursor()  # chạy thẳng cả file, không có tham số => '%' trong SQL an toàn
        for f in sorted(Path(init_dir).glob("*.sql")):
            if "demo" not in f.name:
                cur.execute(f.read_text(encoding="utf-8"))
    db.forget_tables()
