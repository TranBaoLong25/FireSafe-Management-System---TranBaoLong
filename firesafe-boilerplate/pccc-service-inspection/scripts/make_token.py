"""Tạo access token thử để dán vào nút Authorize của Swagger.

Chạy (từ thư mục gốc dự án):
    python scripts/make_token.py                 # đủ quyền cho phần tự kiểm tra
    python scripts/make_token.py inspection:read # chỉ các quyền liệt kê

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
    "inspection:read", "inspection:write",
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


if __name__ == "__main__":
    permissions = sys.argv[1:] or ALL_PERMISSIONS
    payload = {
        "sub": "1",
        "roles": ["DEV"],
        "permissions": permissions,
        "exp": int(time.time()) + 24 * 3600,  # hiệu lực 24 giờ
    }
    print(jwt.encode(payload, read_secret(), algorithm="HS256"))
