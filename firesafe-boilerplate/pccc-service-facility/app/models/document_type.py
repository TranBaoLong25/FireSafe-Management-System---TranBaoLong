from sqlalchemy import Column, Integer, String, Boolean, JSON
from sqlalchemy.orm import relationship

from app.database import Base


class DocumentType(Base):
    """Loại tài liệu PCCC (giấy phép, biên bản, văn bản thẩm duyệt...). Bảng danh mục."""
    __tablename__ = 'document_types'

    document_type_id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(50), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    is_required = Column(Boolean, default=False, nullable=False)

    # True: tài liệu loại này phải có ngày hết hạn
    has_expiry = Column(Boolean, default=False, nullable=False)

    # Danh sách facility_type_id áp dụng, ví dụ [1, 2, 5]
    applicable_facility_types = Column(JSON, nullable=True)

    documents = relationship("Document", back_populates="document_type")
