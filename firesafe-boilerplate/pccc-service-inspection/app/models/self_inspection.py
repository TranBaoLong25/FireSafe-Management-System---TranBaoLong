from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship

from app.database import Base


class SelfInspection(Base):
    """Phiếu tự kiểm tra của cơ sở (UC05)."""
    __tablename__ = 'self_inspections'

    # vừa là PK vừa là FK tới inspections (quan hệ 1-1)
    inspection_id = Column(
        Integer,
        ForeignKey('inspections.inspection_id', ondelete='CASCADE'),
        primary_key=True
    )

    code = Column(String(50), unique=True, nullable=False)

    template_id = Column(
        Integer,
        ForeignKey('inspection_templates.template_id'),
        nullable=False,
        index=True
    )

    # tham chiếu pccc-service-auth
    inspector_user_id = Column(Integer, nullable=False)

    period = Column(String(100), nullable=True)
    note = Column(Text, nullable=True)
    submitted_at = Column(DateTime, nullable=True)   # do API submit ghi
    received_by = Column(Integer, nullable=True)     # cán bộ tiếp nhận, do API receive ghi
    received_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )

    inspection = relationship("Inspection", back_populates="self_inspection")
    template = relationship("InspectionTemplate")
