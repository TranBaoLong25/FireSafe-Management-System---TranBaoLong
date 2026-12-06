from sqlalchemy import Column, Integer, String, Enum
from sqlalchemy.orm import relationship

from app.database import Base


class FacilityType(Base):
    """Loại hình cơ sở (nhà xưởng, chung cư, trường học...). Bảng danh mục."""
    __tablename__ = 'facility_types'

    facility_type_id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(50), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    group_name = Column(String(255), nullable=True)

    # Mức nguy hiểm mặc định cho cơ sở thuộc loại hình này
    default_risk_level = Column(
        Enum('low', 'medium', 'high', name='facility_type_risk_levels'), nullable=True
    )

    facilities = relationship("Facility", back_populates="facility_type")
