from sqlalchemy import CheckConstraint, Column, Integer, String, Date, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship

from app.database import Base


class EquipmentCertificate(Base):
    """Giấy chứng nhận / kiểm định của thiết bị."""
    __tablename__ = 'equipment_certificates'
    __table_args__ = (
        CheckConstraint('expiry_date >= issued_date', name='ck_equipment_certificates_dates'),
    )

    certificate_id = Column(Integer, primary_key=True, autoincrement=True)

    equipment_id = Column(
        Integer,
        ForeignKey('equipment.equipment_id', ondelete='RESTRICT'),
        nullable=False,
        index=True
    )

    certificate_no = Column(String(100), nullable=False)
    issued_date = Column(Date, nullable=True)
    expiry_date = Column(Date, nullable=True, index=True)
    issuing_body = Column(String(255), nullable=True)
    file_url = Column(String(500), nullable=True)

    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    equipment = relationship("Equipment", back_populates="certificates")