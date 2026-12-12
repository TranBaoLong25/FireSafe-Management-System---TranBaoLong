from sqlalchemy import (
    Column, Integer, BigInteger, String, Date, DateTime, Enum, ForeignKey, func
)
from sqlalchemy.orm import relationship

from app.database import Base

from .soft_delete import SoftDeleteMixin


class Document(SoftDeleteMixin, Base):
    """Tài liệu PCCC. Lưu phiên bản HIỆN TẠI; các bản cũ nằm ở DocumentVersion."""
    __tablename__ = 'documents'

    document_id = Column(Integer, primary_key=True, autoincrement=True)

    dossier_id = Column(
        Integer, ForeignKey('fire_safety_dossiers.dossier_id'), nullable=False, index=True
    )
    document_type_id = Column(
        Integer, ForeignKey('document_types.document_type_id'), nullable=False, index=True
    )

    title = Column(String(255), nullable=False)
    document_no = Column(String(100), nullable=True)
    issue_date = Column(Date, nullable=True)
    expiry_date = Column(Date, nullable=True)
    issuing_authority = Column(String(255), nullable=True)

    # Thông tin file của phiên bản hiện tại (chỉ đổi qua API tải phiên bản mới)
    file_url = Column(String(500), nullable=True)
    file_name = Column(String(255), nullable=True)
    file_size = Column(BigInteger, nullable=True)   # byte
    mime_type = Column(String(100), nullable=True)

    # Số phiên bản hiện tại (hệ thống quản lý, bắt đầu từ 1)
    version = Column(Integer, default=1, nullable=False)

    # valid = hiệu lực, expired = hết hạn, revoked = thu hồi
    status = Column(Enum('valid', 'expired', 'revoked', name='document_statuses'),
                    default='valid', nullable=True)

    # tham chiếu pccc-service-auth, chỉ lưu ID
    uploaded_by = Column(Integer, nullable=True)
    uploaded_at = Column(DateTime, server_default=func.now(), nullable=False)

    dossier = relationship("FireSafetyDossier", back_populates="documents")
    document_type = relationship("DocumentType", back_populates="documents")
    versions = relationship(
        "DocumentVersion", back_populates="document", cascade="all, delete-orphan",
        order_by="DocumentVersion.version_no"
    )
    fire_fighting_plans = relationship("FireFightingPlan", back_populates="document")
