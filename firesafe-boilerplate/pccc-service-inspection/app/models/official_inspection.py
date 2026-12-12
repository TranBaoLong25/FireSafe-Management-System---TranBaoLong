from sqlalchemy import Column, Integer, String, Text, Date, DateTime, Enum, ForeignKey, CheckConstraint, func
from sqlalchemy.orm import relationship

from app.database import Base


class OfficialInspection(Base):
    """Cuộc kiểm tra của Công an (UC06)."""
    __tablename__ = 'official_inspections'
    __table_args__ = (
        CheckConstraint(
            'start_time IS NULL OR end_time IS NULL OR end_time >= start_time',
            name='ck_official_inspection_time'
        ),
    )

    # vừa là PK vừa là FK tới inspections (quan hệ 1-1)
    inspection_id = Column(
        Integer,
        ForeignKey('inspections.inspection_id', ondelete='CASCADE'),
        primary_key=True
    )

    code = Column(String(50), unique=True, nullable=False)

    inspection_type = Column(
        Enum('PERIODIC', 'UNEXPECTED', 'PLANNED', 'AFTER_INCIDENT',
                name='official_inspection_types'),
        nullable=False
    )

    # Rỗng khi kiểm tra đột xuất / sau sự cố
    plan_id = Column(
        Integer,
        ForeignKey('inspection_plans.plan_id'),
        nullable=True,
        index=True
    )

    # Dòng kế hoạch tương ứng, để cập nhật trạng thái ASSIGNED -> INSPECTED
    plan_facility_id = Column(
        Integer,
        ForeignKey('inspection_plan_facilities.plan_facility_id'),
        nullable=True
    )

    # Mẫu checklist dùng cho cuộc kiểm tra; có thì mới kiểm tra được "đã ghi đủ mục"
    template_id = Column(
        Integer,
        ForeignKey('inspection_templates.template_id'),
        nullable=True,
        index=True
    )

    decision_no = Column(String(100), nullable=True)
    decision_date = Column(Date, nullable=True)
    scheduled_date = Column(Date, nullable=True)

    # DateTime (không dùng Time) để kiểm tra kéo dài nhiều ngày vẫn đúng
    start_time = Column(DateTime, nullable=True)   # do API start ghi
    end_time = Column(DateTime, nullable=True)     # do API complete ghi
    cancel_reason = Column(Text, nullable=True)

    # tham chiếu pccc-service-auth
    lead_inspector_id = Column(Integer, nullable=False)
    management_unit_id = Column(Integer, nullable=False, index=True)

    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )

    inspection = relationship("Inspection", back_populates="official_inspection")
    plan = relationship("InspectionPlan", back_populates="official_inspections")
    plan_facility = relationship("InspectionPlanFacility", back_populates="official_inspections")

    team_members = relationship(
        "InspectionTeamMember",
        back_populates="official_inspection",
        cascade="all, delete-orphan"
    )

    report = relationship(
        "InspectionReport",
        back_populates="official_inspection",
        uselist=False,
        cascade="all, delete-orphan"
    )
