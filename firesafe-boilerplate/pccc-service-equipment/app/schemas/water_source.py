from typing import Optional

from .common import (
    Latitude, Longitude, NonNegFloat, Strict, WaterSourceStatus, WaterSourceType, partial,
)


class WaterSourceCreate(Strict):
    facility_id: Optional[int] = None  # bỏ trống = nguồn nước công cộng
    source_type: WaterSourceType
    capacity: Optional[NonNegFloat] = None   # m3
    flow_rate: Optional[NonNegFloat] = None  # l/s
    latitude: Optional[Latitude] = None
    longitude: Optional[Longitude] = None
    status: WaterSourceStatus = "USABLE"


WaterSourceUpdate = partial(WaterSourceCreate, "WaterSourceUpdate")


class WaterSourceOut(WaterSourceCreate):
    model_config = {"extra": "ignore"}
    water_source_id: int
