from sqlalchemy import Column, Integer, Float, Enum

from app.database import Base


class WaterSource(Base):
    """Nguồn nước chữa cháy (UC04.04). facility_id trống = nguồn công cộng."""
    __tablename__ = 'water_sources'

    water_source_id = Column(Integer, primary_key=True, autoincrement=True)

    # tham chiếu pccc-service-facility; NULL = nguồn nước công cộng
    facility_id = Column(Integer, nullable=True, index=True)

    # Trụ nước / Bể nước / Hồ ao / Sông suối / Khác
    source_type = Column(
        Enum('HYDRANT', 'TANK', 'POND', 'RIVER_STREAM', 'OTHER', name='water_source_types'),
        nullable=False
    )

    capacity = Column(Float, nullable=True)   # m3
    flow_rate = Column(Float, nullable=True)  # l/s
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    # Sử dụng được / Hạn chế / Hỏng
    status = Column(
        Enum('USABLE', 'LIMITED', 'BROKEN', name='water_source_statuses'),
        default='USABLE',
        nullable=False
    )       