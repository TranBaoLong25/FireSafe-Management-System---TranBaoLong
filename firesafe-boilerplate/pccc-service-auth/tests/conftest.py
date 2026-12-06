"""Test chạy trên CSDL test riêng (pccc_auth_test), không đụng dữ liệu thật.
Tạo CSDL test 1 lần (Docker đang chạy):
    docker compose exec auth-db createdb -U postgres pccc_auth_test
"""
import os
from pathlib import Path
from urllib.parse import quote

import pytest

ROOT = Path(__file__).resolve().parents[2]  # thư mục firesafe-boilerplate


def _env_file(key: str):
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.startswith(f"{key}="):
                return line.split("=", 1)[1].strip()
    return None


SECRET = "test-secret-it-nhat-32-ky-tu-xxxxxxxx"
os.environ["JWT_SECRET"] = SECRET
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL") or (
    f"postgresql+psycopg://postgres:{quote(_env_file('DB_PASSWORD') or 'postgres')}@localhost:5433/pccc_auth_test")

from fastapi.testclient import TestClient  # noqa: E402
from firesafe_common import make_token  # noqa: E402
from firesafe_common.testing import reset_db  # noqa: E402

from app.core.database import db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    reset_db(db, Path(__file__).resolve().parents[1] / "db" / "init")
    return TestClient(app)


def auth(roles=("ADMIN",), permissions=()):
    return {"Authorization": f"Bearer {make_token(SECRET, roles=roles, permissions=permissions)}"}


def new_user(username, password="CanBo@2026", role="INSPECTOR", status="ACTIVE"):
    """Tạo người dùng thẳng trong CSDL (không qua API) để test đăng nhập."""
    from sqlalchemy import text
    from app.core.security import hash_password
    with db.engine.begin() as c:
        uid = c.execute(text("INSERT INTO users (username, password_hash, full_name, status) "
                             "VALUES (:u, :p, :u, :s) RETURNING user_id"),
                        {"u": username, "p": hash_password(password), "s": status}).scalar_one()
        if role:
            c.execute(text("INSERT INTO user_roles (user_id, role_id) SELECT :u, role_id FROM roles WHERE code = :r"),
                      {"u": uid, "r": role})
    return str(uid)
