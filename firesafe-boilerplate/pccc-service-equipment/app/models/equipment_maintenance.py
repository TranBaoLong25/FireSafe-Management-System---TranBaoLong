from sqlalchemy import (
    CheckConstraint, Column, Integer, String, Numeric, Date, DateTime, Enum, ForeignKey, func
)
from sqlalchemy.orm import relationship

from app.database import Base


class EquipmentMaintenance(Base):
    """Lịch sử bảo dưỡng thiết bị (UC04.08).

    Chỉ thêm mới: không sửa, không xóa. Quy tắc này kiểm soát ở router/service;
    khóa ngoại dùng RESTRICT nên cũng không xóa thiết bị còn lịch sử.
    """
    __tablename__ = 'equipment_maintenances'
    __table_args__ = (
        CheckConstraint('cost >= 0', name='ck_equipment_maintenances_cost'),
    )

    maintenance_id = Column(Integer, primary_key=True, autoincrement=True)

    equipment_id = Column(
        Integer,
        ForeignKey('equipment.equipment_id', ondelete='RESTRICT'),
        nullable=False,
        index=True
    )

    maintenance_date = Column(Date, nullable=False)

    maintenance_type = Column(
        Enum('PERIODIC', 'REPAIR', 'INSPECTION', 'REPLACEMENT', name='maintenance_types'),
        nullable=False
    )

    performed_by = Column(String(255), nullable=True)

    result = Column(
        Enum('PASS', 'FAIL', name='maintenance_results'),
        nullable=True
    )

    cost = Column(Numeric(12, 2), nullable=True)
    next_due_date = Column(Date, nullable=True)
    attachment_url = Column(String(500), nullable=True)

    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    equipment = relationship("Equipment", back_populates="maintenances")