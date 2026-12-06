from sqlalchemy import Column, Integer, String, DateTime, func
from sqlalchemy.orm import relationship

from app.database import Base


class Organization(Base):
    """Tổ chức/doanh nghiệp là chủ cơ sở (nối với Facility qua FacilityOwner)."""
    __tablename__ = 'organizations'

    organization_id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    tax_code = Column(String(50), unique=True, nullable=True)
    business_license_no = Column(String(100), nullable=True)
    legal_representative = Column(String(255), nullable=True)
    phone = Column(String(20), nullable=True)
    email = Column(String(120), nullable=True)
    address = Column(String(500), nullable=True)

    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )

    facility_owners = relationship("FacilityOwner", back_populates="organization")
