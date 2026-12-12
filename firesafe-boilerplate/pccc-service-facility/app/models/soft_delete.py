from sqlalchemy import Column, DateTime, Integer


class SoftDeleteMixin:
    """Xóa mềm: bản ghi chỉ bị đánh dấu `deleted_at`, vẫn nằm trong CSDL để khôi phục."""
    deleted_at = Column(DateTime, nullable=True, index=True)
    # tham chiếu pccc-service-auth, chỉ lưu ID người xóa
    deleted_by = Column(Integer, nullable=True)
