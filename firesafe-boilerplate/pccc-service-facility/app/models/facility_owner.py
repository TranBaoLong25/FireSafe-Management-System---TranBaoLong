from sqlalchemy import Column, Integer, Date, Enum, ForeignKey, CheckConstraint
from sqlalchemy.orm import relationship

from app.database import Base


class FacilityOwner(Base):
    """Liên kết cơ sở với tổ chức hoặc cá nhân chịu trách nhiệm (bảng trung gian)."""
    __tablename__ = 'facility_owners'
    __table_args__ = (
        CheckConstraint(
            'organization_id IS NOT NULL OR owner_user_id IS NOT NULL',
            name='ck_facility_owner_has_owner'
        ),
    )

    facility_owner_id = Column(Integer, primary_key=True, autoincrement=True)

    facility_id = Column(
        Integer, ForeignKey('facilities.facility_id'), nullable=False, index=True
    )
    organization_id = Column(
        Integer, ForeignKey('organizations.organization_id'), nullable=True, index=True
    )

    # tham chiếu pccc-service-auth (chủ là cá nhân), chỉ lưu ID
    owner_user_id = Column(Integer, nullable=True)

    role = Column(
        Enum('owner', 'manager', 'fire_safety_officer', name='facility_owner_roles'),
        nullable=False
    )
    from_date = Column(Date, nullable=True)
    to_date = Column(Date, nullable=True)

    facility = relationship("Facility", back_populates="owners")
    organization = relationship("Organization", back_populates="facility_owners")
