from sqlalchemy import Column, Integer, Date, Enum, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship

from app.database import Base


class InspectionPlanFacility(Base):
    """Cơ sở thuộc kế hoạch kiểm tra."""
    __tablename__ = 'inspection_plan_facilities'
    __table_args__ = (
        UniqueConstraint('plan_id', 'facility_id', name='uq_plan_facility'),
    )

    plan_facility_id = Column(Integer, primary_key=True, autoincrement=True)

    plan_id = Column(
        Integer,
        ForeignKey('inspection_plans.plan_id', ondelete='CASCADE'),
        nullable=False,
        index=True
    )

    # tham chiếu pccc-service-facility
    facility_id = Column(Integer, nullable=False, index=True)

    scheduled_date = Column(Date, nullable=True)

    status = Column(
        Enum('NOT_STARTED', 'ASSIGNED', 'INSPECTED', 'CANCELLED', name='plan_facility_statuses'),
        default='NOT_STARTED',
        nullable=False
    )

    plan = relationship("InspectionPlan", back_populates="facilities")

    official_inspections = relationship(
        "OfficialInspection",
        back_populates="plan_facility"
    )
