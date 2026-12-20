from sqlalchemy import Column, Integer, String, Text, Date, DateTime, Enum, ForeignKey, func
from sqlalchemy.orm import relationship

from app.database import Base


class InspectionReport(Base):
    """Biên bản kiểm tra chính thức.

    DRAFT -> PARTIALLY_SIGNED (cán bộ đã ký) -> SIGNED (cơ sở đã ký)
                                             -> REFUSED (cơ sở từ chối ký)
    SIGNED hoặc REFUSED -> SENT (đã gửi bản sao cho cơ sở và Manager)
    Chữ ký, lý do từ chối và ảnh nằm ở bảng inspection_report_signatures.
    """
    __tablename__ = 'inspection_reports'

    inspection_report_id = Column(Integer, primary_key=True, autoincrement=True)

    # unique=True: mỗi cuộc kiểm tra chỉ có 1 biên bản.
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

    status = Column(
        Enum('DRAFT', 'PARTIALLY_SIGNED', 'SIGNED', 'REFUSED', 'SENT',
             name='inspection_report_statuses'),
        default='DRAFT',
        nullable=False
    )

    generated_at = Column(DateTime, nullable=True)  # có giá trị nếu do hệ thống tự tạo dự thảo
    sent_at = Column(DateTime, nullable=True)       # do API send ghi
    sent_by = Column(Integer, nullable=True)

    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )

    official_inspection = relationship("OfficialInspection", back_populates="report")

    signatures = relationship(
        "InspectionReportSignature",
        back_populates="report",
        cascade="all, delete-orphan",
        order_by="InspectionReportSignature.signature_id"
    )
