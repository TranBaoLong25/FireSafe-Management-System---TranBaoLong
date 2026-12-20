"""Tạo access token thử để dán vào nút Authorize của Swagger.

Chạy (từ thư mục gốc dự án):
    python scripts/make_token.py                         # đủ mọi quyền của phần kiểm tra
    python scripts/make_token.py inspection:read         # chỉ các quyền liệt kê

JWT_SECRET lấy từ biến môi trường hoặc từ file .env. Chỉ dùng khi phát triển.
"""
import os
import sys
import time
from pathlib import Path

import jwt

ALL_PERMISSIONS = [
    "checklist:read", "checklist:write",
    "self_inspection:read", "self_inspection:write",
    "inspection:read", "inspection:write", "inspection:approve",
    "finding:read", "finding:write",
]


def read_secret():
    secret = os.getenv("JWT_SECRET")
    env_file = Path(".env")
    if not secret and env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("JWT_SECRET="):
                secret = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not secret:
        sys.exit("Không tìm thấy JWT_SECRET: đặt biến môi trường hoặc điền vào file .env")
    return secret


def build_token(permissions=None, user_id=1):
    payload = {
        "sub": str(user_id),
        "roles": ["DEV"],
        "permissions": list(permissions or ALL_PERMISSIONS),
        "exp": int(time.time()) + 24 * 3600,  # hiệu lực 24 giờ
    }
    return jwt.encode(payload, read_secret(), algorithm="HS256")


if __name__ == "__main__":
    print(build_token(sys.argv[1:] or None))
