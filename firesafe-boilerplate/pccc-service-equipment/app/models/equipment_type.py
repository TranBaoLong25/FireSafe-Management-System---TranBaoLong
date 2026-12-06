from sqlalchemy import CheckConstraint, Column, Enum, Integer, String
from sqlalchemy.orm import relationship

from app.database import Base


class EquipmentType(Base):
    """Loại thiết bị PCCC, thuộc một trong 6 nhóm hạng mục của UC04."""
    __tablename__ = 'equipment_types'
    __table_args__ = (
        CheckConstraint('maintenance_cycle_days > 0', name='ck_equipment_types_cycle_positive'),
    )

    equipment_type_id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(50), unique=True, nullable=False)
    name = Column(String(255), nullable=False)

    # 6 nhóm theo đặc tả UC04.01 - UC04.06
    category = Column(
        Enum(
            'FIRE_EXTINGUISHING_EQUIPMENT',  # Phương tiện chữa cháy
            'FIRE_ALARM_SYSTEM',             # Hệ thống báo cháy
            'FIRE_FIGHTING_SYSTEM',          # Hệ thống chữa cháy
            'WATER_SUPPLY',                  # Nguồn nước chữa cháy
            'EVACUATION_ROUTE',              # Lối thoát nạn
            'ELECTRICAL_SYSTEM',             # Hệ thống điện liên quan PCCC
            name='equipment_groups'
        ),
        nullable=False,
        index=True
    )

    # chu kỳ bảo dưỡng (ngày), dùng để tự tính ngày bảo dưỡng kế tiếp
    maintenance_cycle_days = Column(Integer, nullable=True)
    standard_ref = Column(String(255), nullable=True)

    equipments = relationship("Equipment", back_populates="equipment_type")