from sqlalchemy import (
    Column, BigInteger, Integer, String, Text, DateTime, ForeignKey, UniqueConstraint, func
)
from sqlalchemy.orm import relationship

from app.database import Base


class DocumentVersion(Base):
    """Lịch sử phiên bản của tài liệu (mỗi lần tải file mới thêm một dòng)."""
    __tablename__ = 'document_versions'
    __table_args__ = (
        UniqueConstraint('document_id', 'version_no', name='uq_document_version_no'),
    )

    document_version_id = Column(Integer, primary_key=True, autoincrement=True)
    document_id = Column(
        Integer, ForeignKey('documents.document_id'), nullable=False, index=True
    )
    version_no = Column(Integer, nullable=False)
    file_url = Column(String(500), nullable=False)

    # Thông tin file của phiên bản này
    file_name = Column(String(255), nullable=True)
    file_size = Column(BigInteger, nullable=True)   # byte
    mime_type = Column(String(100), nullable=True)
    # Đường dẫn file trong kho lưu trữ của service; None nếu chỉ lưu liên kết ngoài (file_url)
    storage_key = Column(String(500), nullable=True)

    # tham chiếu pccc-service-auth, chỉ lưu ID
    uploaded_by = Column(Integer, nullable=True)
    uploaded_at = Column(DateTime, server_default=func.now(), nullable=False)
    change_note = Column(Text, nullable=True)

    document = relationship("Document", back_populates="versions")
