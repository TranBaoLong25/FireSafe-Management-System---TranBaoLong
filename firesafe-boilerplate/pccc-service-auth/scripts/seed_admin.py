"""Tạo tài khoản ADMIN đầu tiên. Chạy trong thư mục pccc-service-auth:
    python scripts/seed_admin.py
Đọc ADMIN_USERNAME, ADMIN_PASSWORD (và DATABASE_URL) từ biến môi trường hoặc file .env."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import text  # noqa: E402

from app.core.database import db  # noqa: E402
from app.core.security import hash_password  # noqa: E402

username = os.environ.get("ADMIN_USERNAME", "admin")
password = os.environ.get("ADMIN_PASSWORD")
if not password or len(password) < 8:
    sys.exit("Cần ADMIN_PASSWORD (ít nhất 8 ký tự)")

with db.engine.begin() as c:
    uid = c.execute(text("INSERT INTO users (username, password_hash, full_name) VALUES (:u, :p, 'Quản trị hệ thống') "
                         "ON CONFLICT (username) DO UPDATE SET password_hash = EXCLUDED.password_hash RETURNING user_id"),
                    {"u": username, "p": hash_password(password)}).scalar_one()
    c.execute(text("INSERT INTO user_roles (user_id, role_id) SELECT :u, role_id FROM roles WHERE code = 'ADMIN' "
                   "AND NOT EXISTS (SELECT 1 FROM user_roles ur JOIN roles r USING (role_id) "
                   "WHERE ur.user_id = :u AND r.code = 'ADMIN')"), {"u": uid})
print(f"Đã tạo / cập nhật tài khoản ADMIN: {username}")
