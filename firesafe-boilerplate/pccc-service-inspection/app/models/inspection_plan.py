from sqlalchemy import Column, Integer, String, Text, DateTime, Enum, CheckConstraint, func
from sqlalchemy.orm import relationship

from app.database import Base


class InspectionPlan(Base):
    """Kế hoạch kiểm tra của Công an."""
    __tablename__ = 'inspection_plans'
    __table_args__ = (
        CheckConstraint(
            'quarter IS NULL OR quarter BETWEEN 1 AND 4',
            name='ck_inspection_plan_quarter'
        ),
    )

    plan_id = Column(Integer, primary_key=True, autoincrement=True)

    code = Column(String(50), unique=True, nullable=False)
    name = Column(String(255), nullable=False)

    year = Column(Integer, nullable=False)
    quarter = Column(Integer, nullable=True)

    # tham chiếu pccc-service-auth
    unit_id = Column(Integer, nullable=False, index=True)
    approved_by = Column(Integer, nullable=True)   # do API approve ghi
    approved_at = Column(DateTime, nullable=True)
    submitted_at = Column(DateTime, nullable=True)  # do API submit (trình) ghi
    cancel_reason = Column(Text, nullable=True)
    cancelled_by = Column(Integer, nullable=True)
    cancelled_at = Column(DateTime, nullable=True)

    status = Column(
        Enum('DRAFT', 'PENDING_APPROVAL', 'APPROVED', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED',
             name='inspection_plan_statuses'),
        default='DRAFT',
        nullable=False
    )

    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )

    facilities = relationship(
        "InspectionPlanFacility",
        back_populates="plan",
        cascade="all, delete-orphan"
    )

    official_inspections = relationship(
        "OfficialInspection",
        back_populates="plan"
    )
