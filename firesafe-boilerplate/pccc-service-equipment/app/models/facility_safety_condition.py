from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Enum, ForeignKey, UniqueConstraint, func
)
from sqlalchemy.orm import relationship

from app.database import Base


class FacilitySafetyCondition(Base):
    """Kết quả đánh giá một cơ sở theo từng điều kiện an toàn."""
    __tablename__ = 'facility_safety_conditions'
    __table_args__ = (
        UniqueConstraint('facility_id', 'safety_condition_id',
                         name='uq_facility_safety_conditions_facility_condition'),
    )

    facility_safety_condition_id = Column(Integer, primary_key=True, autoincrement=True)

    # tham chiếu pccc-service-facility (chỉ lưu ID)
    facility_id = Column(Integer, nullable=False, index=True)

    safety_condition_id = Column(
        Integer,
        ForeignKey('safety_conditions.safety_condition_id', ondelete='RESTRICT'),
        nullable=False,
        index=True
    )

    compliance_status = Column(
        Enum('NOT_ASSESSED', 'PASS', 'FAIL', name='compliance_statuses'),
        default='NOT_ASSESSED',
        nullable=False
    )

    assessed_at = Column(DateTime, nullable=True)

    # tham chiếu pccc-service-auth (chỉ lưu ID)
    assessed_by = Column(Integer, nullable=True)

    note = Column(Text, nullable=True)
    evidence_url = Column(String(500), nullable=True)

    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    safety_condition = relationship("SafetyCondition", back_populates="facility_conditions")