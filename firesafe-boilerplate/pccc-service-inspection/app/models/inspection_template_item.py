from sqlalchemy import Column, Integer, String, Text, Boolean, Enum, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship

from app.database import Base


class InspectionTemplateItem(Base):
    """Tiêu chí trong mẫu kiểm tra."""
    __tablename__ = 'inspection_template_items'
    __table_args__ = (
        UniqueConstraint('template_id', 'order_no', name='uq_template_item_order'),
        UniqueConstraint('template_id', 'item_code', name='uq_template_item_code'),
    )

    template_item_id = Column(Integer, primary_key=True, autoincrement=True)

    template_id = Column(
        Integer,
        ForeignKey('inspection_templates.template_id', ondelete='CASCADE'),
        nullable=False,
        index=True
    )

    order_no = Column(Integer, nullable=False)

    # Mã tiêu chí dùng để ghép tiêu chí của mẫu Công an với mẫu tự kiểm tra (UC06.05).
    # Không có mã thì ghép theo nội dung tiêu chí.
    item_code = Column(String(50), nullable=True)
    content = Column(Text, nullable=False)
    group_name = Column(String(150), nullable=True)
    legal_basis = Column(Text, nullable=True)
    is_critical = Column(Boolean, default=False, nullable=False)

    # True: khi trả lời tiêu chí này bắt buộc đính kèm ảnh/tài liệu minh chứng
    require_evidence = Column(Boolean, default=False, nullable=False)

    answer_type = Column(
        Enum('YES_NO', 'PASS_FAIL', 'TEXT', 'NUMBER', name='inspection_answer_types'),
        default='PASS_FAIL',
        nullable=False
    )

    template = relationship("InspectionTemplate", back_populates="items")

    result_items = relationship(
        "InspectionResultItem",
        back_populates="template_item"
    )
