from sqlalchemy import Column, Integer, String, Boolean, ForeignKey
from sqlalchemy.orm import relationship

from app.database import Base


class FacilityContact(Base):
    """Người liên hệ của cơ sở (tối đa 1 đầu mối chính, xử lý ở service)."""
    __tablename__ = 'facility_contacts'

    contact_id = Column(Integer, primary_key=True, autoincrement=True)
    facility_id = Column(
        Integer, ForeignKey('facilities.facility_id'), nullable=False, index=True
    )
    full_name = Column(String(255), nullable=False)
    position = Column(String(255), nullable=True)
    phone = Column(String(20), nullable=True)
    email = Column(String(120), nullable=True)
    is_primary = Column(Boolean, default=False, nullable=False)

    facility = relationship("Facility", back_populates="contacts")
