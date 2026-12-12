from sqlalchemy import Column, Integer, String, Float, DateTime, Enum, ForeignKey, func
from sqlalchemy.orm import relationship

from app.database import Base

from .soft_delete import SoftDeleteMixin


class FireSafetyDossier(SoftDeleteMixin, Base):
    """Hồ sơ PCCC của cơ sở: tập hợp các tài liệu PCCC (Document)."""
    __tablename__ = 'fire_safety_dossiers'

    dossier_id = Column(Integer, primary_key=True, autoincrement=True)
    facility_id = Column(
        Integer, ForeignKey('facilities.facility_id'), nullable=False, index=True
    )
    dossier_no = Column(String(100), unique=True, nullable=True)

    status = Column(
        Enum('complete', 'incomplete', 'needs_review', name='dossier_statuses'),
        default='incomplete', nullable=True
    )
    # Tỷ lệ đầy đủ tài liệu, 0-100 (%)
    completeness_percent = Column(Float, default=0, nullable=True)
    last_reviewed_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )

    facility = relationship("Facility", back_populates="dossiers")
    documents = relationship("Document", back_populates="dossier",
                             cascade="all, delete-orphan")
