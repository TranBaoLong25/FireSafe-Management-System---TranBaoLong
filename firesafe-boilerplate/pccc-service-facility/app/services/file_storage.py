"""Lưu và đọc file tài liệu (PDF, PNG, JPG) trên đĩa của service.

Tên file trên đĩa do hệ thống sinh (`{document_id}/v{số phiên bản}/{uuid}{đuôi}`), không
dùng tên người dùng gửi nên không thể ghi đè hay thoát khỏi thư mục lưu trữ. Loại file
được kiểm tra bằng đuôi VÀ chữ ký đầu file (không tin Content-Type của client).
Khi chạy Docker, mount volume vào UPLOAD_DIR để file không mất khi container khởi động lại.
"""
import os
import uuid
from pathlib import Path

from app.config import max_upload_bytes, upload_dir
from app.errors import NotFoundError, PayloadTooLargeError, ValidationError

# đuôi file -> (mime, chữ ký đầu file)
ALLOWED = {
    ".pdf": ("application/pdf", b"%PDF-"),
    ".png": ("image/png", b"\x89PNG\r\n\x1a\n"),
    ".jpg": ("image/jpeg", b"\xff\xd8\xff"),
    ".jpeg": ("image/jpeg", b"\xff\xd8\xff"),
}


def clean_name(filename: str) -> str:
    """Chỉ lấy tên file, bỏ đường dẫn, giới hạn 255 ký tự."""
    name = os.path.basename((filename or "").replace("\\", "/")).strip()
    return name[:255]


def read_limited(upload) -> bytes:
    """Đọc nội dung file tải lên, từ chối file rỗng hoặc quá lớn."""
    limit = max_upload_bytes()
    data = upload.file.read(limit + 1)
    if len(data) > limit:
        raise PayloadTooLargeError(f"File vượt quá giới hạn {limit // (1024 * 1024)} MB")
    if not data:
        raise ValidationError("Dữ liệu không hợp lệ", {"file": "File rỗng"})
    return data


def detect(filename: str, data: bytes):
    """Trả về (đuôi, mime) nếu file hợp lệ, ngược lại ném ValidationError."""
    ext = os.path.splitext(filename or "")[1].lower()
    if ext not in ALLOWED:
        raise ValidationError(
            "Dữ liệu không hợp lệ", {"file": "Chỉ nhận file PDF, PNG, JPG (JPEG)"})
    mime, signature = ALLOWED[ext]
    if not data.startswith(signature):
        raise ValidationError(
            "Dữ liệu không hợp lệ", {"file": "Nội dung file không khớp với đuôi file"})
    return ext, mime


def save(document_id: int, version_no: int, ext: str, data: bytes) -> str:
    """Ghi file, trả về storage_key (đường dẫn tương đối trong thư mục lưu trữ)."""
    key = f"{document_id}/v{version_no}/{uuid.uuid4().hex}{ext}"
    path = path_of(key)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return key


def path_of(storage_key: str) -> Path:
    """Đường dẫn thật của file; chặn mọi khóa trỏ ra ngoài thư mục lưu trữ."""
    root = upload_dir().resolve()
    path = (root / storage_key).resolve()
    if root != path and root not in path.parents:
        raise NotFoundError("Không tìm thấy file")
    return path


def remove(storage_key: str):
    try:
        path_of(storage_key).unlink(missing_ok=True)
    except NotFoundError:
        pass
