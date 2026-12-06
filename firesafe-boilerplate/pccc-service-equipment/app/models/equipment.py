from sqlalchemy import Column, Integer, String, Float, Date, DateTime, Enum, ForeignKey, func
from sqlalchemy.orm import relationship

from app.database import Base


class Equipment(Base):
    """Thiết bị PCCC của cơ sở (UC04.01 - UC04.07)."""
    __tablename__ = 'equipment'

    equipment_id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(50), unique=True, nullable=False)

    # tham chiếu pccc-service-facility (chỉ lưu ID)
    facility_id = Column(Integer, nullable=False, index=True)

    equipment_type_id = Column(
        Integer,
        ForeignKey('equipment_types.equipment_type_id', ondelete='RESTRICT'),
        nullable=False,
        index=True
    )

    name = Column(String(255), nullable=False)
    manufacturer = Column(String(255), nullable=True)
    model = Column(String(100), nullable=True)
    serial_number = Column(String(100), nullable=True)
    location_description = Column(String(500), nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    install_date = Column(Date, nullable=True)
    manufacture_date = Column(Date, nullable=True)
    warranty_expiry_date = Column(Date, nullable=True)

    # Đang hoạt động / Hỏng / Cần thay thế
    status = Column(
        Enum('ACTIVE', 'BROKEN', 'NEEDS_REPLACEMENT', name='equipment_statuses'),
        default='ACTIVE',
        nullable=False,
        index=True
    )

    next_maintenance_date = Column(Date, nullable=True, index=True)
    qr_code = Column(String(500), unique=True, nullable=True)

    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )

    equipment_type = relationship("EquipmentType", back_populates="equipments")
    maintenances = relationship("EquipmentMaintenance", back_populates="equipment")
    certificates = relationship("EquipmentCertificate", back_populates="equipment")