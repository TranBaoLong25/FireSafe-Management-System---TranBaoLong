from sqlalchemy import Column, Integer, Text, Date, JSON, Enum, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship

from app.database import Base


class InspectionResultItem(Base):
    """Kết quả từng tiêu chí (dùng chung cho tự kiểm tra và kiểm tra Công an)."""
    __tablename__ = 'inspection_result_items'
    __table_args__ = (
        UniqueConstraint('inspection_id', 'template_item_id', name='uq_result_inspection_item'),
    )

    result_item_id = Column(Integer, primary_key=True, autoincrement=True)

    inspection_id = Column(
        Integer,
        ForeignKey('inspections.inspection_id', ondelete='CASCADE'),
        nullable=False,
        index=True
    )

    template_item_id = Column(
        Integer,
        ForeignKey('inspection_template_items.template_item_id'),
        nullable=False
    )

    result = Column(
        Enum('PASS', 'FAIL', 'NOT_APPLICABLE', name='inspection_item_results'),
        nullable=False
    )

    # Giá trị cho tiêu chí có answer_type = NUMBER hoặc TEXT
    answer_value = Column(Text, nullable=True)

    finding = Column(Text, nullable=True)
    recommendation = Column(Text, nullable=True)

    # Bắt buộc khi result = FAIL (phiếu tự kiểm tra)
    remediation_deadline = Column(Date, nullable=True)

    # Danh sách URL (hoặc file_id nếu dùng dịch vụ upload) minh chứng
    evidence_urls = Column(JSON, nullable=True)

    inspection = relationship("Inspection", back_populates="result_items")
    template_item = relationship("InspectionTemplateItem", back_populates="result_items")
