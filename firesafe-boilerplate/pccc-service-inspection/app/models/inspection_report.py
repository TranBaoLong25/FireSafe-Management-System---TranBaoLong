from sqlalchemy import Column, Integer, String, Text, Date, DateTime, Enum, ForeignKey, func
from sqlalchemy.orm import relationship

from app.database import Base


class InspectionReport(Base):
    """Biên bản kiểm tra chính thức."""
    __tablename__ = 'inspection_reports'

    inspection_report_id = Column(Integer, primary_key=True, autoincrement=True)

    # unique=True: mỗi cuộc kiểm tra chỉ có 1 biên bản.
    # Nếu cần biên bản bổ sung thì bỏ unique và đổi relationship thành uselist=True.
    official_inspection_id = Column(
        Integer,
        ForeignKey('official_inspections.inspection_id', ondelete='CASCADE'),
        unique=True,
        nullable=False
    )

    report_no = Column(String(100), unique=True, nullable=False)
    report_date = Column(Date, nullable=False)

    content = Column(Text, nullable=True)
    conclusion = Column(Text, nullable=True)
    facility_representative = Column(String(255), nullable=True)
    signed_file_url = Column(String(500), nullable=True)  # do API sign ghi
    signed_by = Column(Integer, nullable=True)
    signed_at = Column(DateTime, nullable=True)

    status = Column(
        Enum('DRAFT', 'SIGNED', 'SENT', name='inspection_report_statuses'),
        default='DRAFT',
        nullable=False
    )

    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )

    official_inspection = relationship("OfficialInspection", back_populates="report")
