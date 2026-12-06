from sqlalchemy import Column, Integer, Date, DateTime, Enum, func
from sqlalchemy.orm import relationship

from app.database import Base


class Inspection(Base):
    """Bảng cha chung của SelfInspection và OfficialInspection."""
    __tablename__ = 'inspections'

    inspection_id = Column(Integer, primary_key=True, autoincrement=True)

    inspection_kind = Column(
        Enum('SELF', 'OFFICIAL', name='inspection_kinds'),
        nullable=False
    )

    # tham chiếu pccc-service-facility
    facility_id = Column(Integer, nullable=False, index=True)

    inspection_date = Column(Date, nullable=False)

    overall_result = Column(
        Enum('PASS', 'FAIL', 'CONDITIONAL_PASS', name='inspection_overall_results'),
        nullable=True
    )

    # SELF:     DRAFT -> SUBMITTED -> RECEIVED
    # OFFICIAL: PLANNED -> IN_PROGRESS -> COMPLETED | CANCELLED
    # Việc kiểm tra trạng thái nào hợp lệ với kind nào làm ở service layer.
    status = Column(
        Enum(
            'DRAFT', 'SUBMITTED', 'RECEIVED',
            'PLANNED', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED',
            name='inspection_statuses'
        ),
        default='DRAFT',
        nullable=False,
        index=True
    )

    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )

    self_inspection = relationship(
        "SelfInspection",
        back_populates="inspection",
        uselist=False,
        cascade="all, delete-orphan"
    )

    official_inspection = relationship(
        "OfficialInspection",
        back_populates="inspection",
        uselist=False,
        cascade="all, delete-orphan"
    )

    result_items = relationship(
        "InspectionResultItem",
        back_populates="inspection",
        cascade="all, delete-orphan"
    )
