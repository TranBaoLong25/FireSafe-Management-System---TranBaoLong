from sqlalchemy import Column, Integer, String, Boolean, DateTime, Enum, UniqueConstraint, func
from sqlalchemy.orm import relationship

from app.database import Base


class InspectionTemplate(Base):
    """Mẫu kiểm tra PCCC (checklist)."""
    __tablename__ = 'inspection_templates'
    __table_args__ = (
        # code không unique riêng, vì cùng một mã có nhiều phiên bản
        UniqueConstraint('code', 'version', name='uq_inspection_template_code_version'),
    )

    template_id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(50), nullable=False)
    name = Column(String(255), nullable=False)

    inspection_kind = Column(
        Enum('SELF', 'OFFICIAL', name='inspection_template_kinds'),
        nullable=False
    )

    # tham chiếu pccc-service-facility (chỉ lưu ID)
    facility_type_id = Column(Integer, nullable=True)

    version = Column(Integer, default=1, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )

    items = relationship(
        "InspectionTemplateItem",
        back_populates="template",
        cascade="all, delete-orphan",
        order_by="InspectionTemplateItem.order_no"
    )
