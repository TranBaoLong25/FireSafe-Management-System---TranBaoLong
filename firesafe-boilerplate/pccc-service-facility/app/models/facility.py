from sqlalchemy import (
    Column, Integer, String, Float, Boolean, Date, DateTime, Enum, ForeignKey, func
)
from sqlalchemy.orm import relationship

from app.database import Base

from .soft_delete import SoftDeleteMixin


class Facility(SoftDeleteMixin, Base):
    """Cơ sở thuộc diện kiểm tra/quản lý PCCC (đối tượng trung tâm của service)."""
    __tablename__ = 'facilities'

    facility_id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(50), unique=True, nullable=False)
    name = Column(String(255), nullable=False)

    facility_type_id = Column(
        Integer, ForeignKey('facility_types.facility_type_id'), nullable=False, index=True
    )

    # tham chiếu pccc-service-auth (đơn vị Công an quản lý địa bàn), chỉ lưu ID
    management_unit_id = Column(Integer, nullable=True, index=True)

    # low = thấp, medium = trung bình, high = cao
    risk_level = Column(Enum('low', 'medium', 'high', name='facility_risk_levels'),
                        default='low', nullable=True)
    is_fire_safety_managed = Column(Boolean, default=False, nullable=False)

    address = Column(String(500), nullable=True)
    province_code = Column(String(20), nullable=True)
    district_code = Column(String(20), nullable=True)
    ward_code = Column(String(20), nullable=True)

    # Tọa độ phục vụ bản đồ GIS
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    # Quy mô công trình
    total_area = Column(Float, nullable=True)       # tổng diện tích (m2)
    building_area = Column(Float, nullable=True)    # diện tích xây dựng (m2)
    floors = Column(Integer, nullable=True)
    height = Column(Float, nullable=True)           # chiều cao (m)
    employee_count = Column(Integer, nullable=True)

    operation_start_date = Column(Date, nullable=True)
    business_line = Column(String(255), nullable=True)

    # active = hoạt động, suspended = tạm ngừng, closed = đã đóng
    status = Column(Enum('active', 'suspended', 'closed', name='facility_statuses'),
                    default='active', nullable=True)

    # tham chiếu pccc-service-auth, chỉ lưu ID
    created_by = Column(Integer, nullable=True)
    updated_by = Column(Integer, nullable=True)

    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )

    facility_type = relationship("FacilityType", back_populates="facilities")
    owners = relationship("FacilityOwner", back_populates="facility",
                          cascade="all, delete-orphan")
    contacts = relationship("FacilityContact", back_populates="facility",
                            cascade="all, delete-orphan")
    dossiers = relationship("FireSafetyDossier", back_populates="facility",
                            cascade="all, delete-orphan")
    fire_fighting_plans = relationship("FireFightingPlan", back_populates="facility",
                                       cascade="all, delete-orphan")
