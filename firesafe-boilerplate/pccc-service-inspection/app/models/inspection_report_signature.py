from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Enum, ForeignKey, JSON, UniqueConstraint, func
)
from sqlalchemy.orm import relationship

from app.database import Base


class InspectionReportSignature(Base):
    """Chữ ký hoặc việc từ chối ký trên biên bản.

    Mỗi biên bản có tối đa 2 bản ghi: một của cán bộ (OFFICER) và một của đại diện
    cơ sở (FACILITY). Cơ sở từ chối ký thì decision = REFUSED, bắt buộc có lý do và ảnh.
    """
    __tablename__ = 'inspection_report_signatures'
    __table_args__ = (
        UniqueConstraint('report_id', 'signer_role', name='uq_report_signer_role'),
    )

    signature_id = Column(Integer, primary_key=True, autoincrement=True)

    report_id = Column(
        Integer,
        ForeignKey('inspection_reports.inspection_report_id', ondelete='CASCADE'),
        nullable=False,
        index=True
    )

    signer_role = Column(Enum('OFFICER', 'FACILITY', name='report_signer_roles'), nullable=False)
    decision = Column(Enum('SIGNED', 'REFUSED', name='report_signature_decisions'), nullable=False)

    # tham chiếu pccc-service-auth: cán bộ lấy từ token; đại diện cơ sở có thể không có tài khoản
    signer_user_id = Column(Integer, nullable=True)
    signer_name = Column(String(255), nullable=True)
    signer_position = Column(String(150), nullable=True)

    signed_at = Column(DateTime, nullable=False)  # thời điểm ký hoặc từ chối
    signed_file_url = Column(String(500), nullable=True)  # bản scan có chữ ký (nếu có)
    note = Column(Text, nullable=True)

    refusal_reason = Column(Text, nullable=True)  # bắt buộc khi REFUSED
    evidence_urls = Column(JSON, nullable=True)   # ảnh minh chứng, bắt buộc khi REFUSED

    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    report = relationship("InspectionReport", back_populates="signatures")
