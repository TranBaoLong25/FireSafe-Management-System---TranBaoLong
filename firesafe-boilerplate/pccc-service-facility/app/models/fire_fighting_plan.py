from sqlalchemy import Column, Integer, String, Date, DateTime, Enum, ForeignKey, func
from sqlalchemy.orm import relationship

from app.database import Base


class FireFightingPlan(Base):
    """Phương án chữa cháy của cơ sở (cấp cơ sở, cơ quan Công an, cứu nạn cứu hộ)."""
    __tablename__ = 'fire_fighting_plans'

    fire_fighting_plan_id = Column(Integer, primary_key=True, autoincrement=True)
    facility_id = Column(
        Integer, ForeignKey('facilities.facility_id'), nullable=False, index=True
    )

    plan_type = Column(
        Enum('facility', 'police', 'rescue', name='fire_fighting_plan_types'),
        nullable=False
    )
    approved_date = Column(Date, nullable=True)

    # tham chiếu pccc-service-auth, chỉ lưu ID
    approved_by = Column(Integer, nullable=True)

    drill_frequency = Column(String(100), nullable=True)
    last_drill_date = Column(Date, nullable=True)

    # File phương án (có thể chưa đính kèm)
    document_id = Column(
        Integer, ForeignKey('documents.document_id'), nullable=True, index=True
    )

    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )

    facility = relationship("Facility", back_populates="fire_fighting_plans")
    document = relationship("Document", back_populates="fire_fighting_plans")
