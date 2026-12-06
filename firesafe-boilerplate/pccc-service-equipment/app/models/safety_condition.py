from sqlalchemy import JSON, Column, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


class SafetyCondition(Base):
    """Danh mục điều kiện an toàn PCCC (Luật PCCC và CNCH 2024, NĐ 105/2025)."""
    __tablename__ = 'safety_conditions'

    safety_condition_id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(50), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    category = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    legal_basis = Column(Text, nullable=True)

    # danh sách facility_type_id áp dụng (tham chiếu pccc-service-facility); NULL = mọi loại cơ sở
    applicable_facility_types = Column(JSON, nullable=True)

    facility_conditions = relationship(
        "FacilitySafetyCondition", back_populates="safety_condition"
    )