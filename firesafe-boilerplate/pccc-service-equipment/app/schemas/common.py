"""Kiểu dùng chung cho schema Pydantic (đồng thời là tài liệu Swagger)."""
from datetime import datetime, timezone
from decimal import Decimal
from typing import Annotated, Generic, Literal, Optional, TypeVar

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints, create_model

T = TypeVar("T")

# ---- Giá trị enum (khớp với model) ---------------------------------------
# 6 nhóm hạng mục theo đặc tả UC04.01 - UC04.06
EquipmentGroup = Literal[
    "FIRE_EXTINGUISHING_EQUIPMENT",  # Phương tiện chữa cháy
    "FIRE_ALARM_SYSTEM",             # Hệ thống báo cháy
    "FIRE_FIGHTING_SYSTEM",          # Hệ thống chữa cháy
    "WATER_SUPPLY",                  # Nguồn nước chữa cháy
    "EVACUATION_ROUTE",              # Lối thoát nạn
    "ELECTRICAL_SYSTEM",             # Hệ thống điện liên quan PCCC
]
# Tình trạng thiết bị: Đang hoạt động / Hỏng / Cần thay thế
EquipmentStatus = Literal["ACTIVE", "BROKEN", "NEEDS_REPLACEMENT"]
MaintenanceType = Literal["PERIODIC", "REPAIR", "INSPECTION", "REPLACEMENT"]
MaintenanceResult = Literal["PASS", "FAIL"]
ComplianceStatus = Literal["NOT_ASSESSED", "PASS", "FAIL"]
WaterSourceType = Literal["HYDRANT", "TANK", "POND", "RIVER_STREAM", "OTHER"]
WaterSourceStatus = Literal["USABLE", "LIMITED", "BROKEN"]

# ---- Chuỗi có giới hạn độ dài (khớp độ dài cột) ---------------------------
Str50 = Annotated[str, StringConstraints(max_length=50)]
Str100 = Annotated[str, StringConstraints(max_length=100)]
Str255 = Annotated[str, StringConstraints(max_length=255)]
Str500 = Annotated[str, StringConstraints(max_length=500)]

# ---- Số có giới hạn ---------------------------------------------------------
PositiveInt = Annotated[int, Field(gt=0)]
NonNegFloat = Annotated[float, Field(ge=0)]
Latitude = Annotated[float, Field(ge=-90, le=90)]
Longitude = Annotated[float, Field(ge=-180, le=180)]
Money = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]


def _naive_utc(value: datetime) -> datetime:
    """Lưu UTC không múi giờ."""
    return value.astimezone(timezone.utc).replace(tzinfo=None) if value.tzinfo else value


NaiveDateTime = Annotated[datetime, AfterValidator(_naive_utc)]


# ---- Lớp cơ sở ---------------------------------------------------------------
class Strict(BaseModel):
    """Body gửi lên: từ chối trường lạ."""
    model_config = ConfigDict(extra="forbid")


class Meta(BaseModel):
    page: int
    limit: int
    total: int
    total_pages: int


class Page(BaseModel, Generic[T]):
    data: list[T]
    meta: Meta


class Envelope(BaseModel, Generic[T]):
    data: T


class Deleted(BaseModel):
    id: int


def partial(model: type[BaseModel], name: str, exclude=()) -> type[BaseModel]:
    """Sinh schema cập nhật: mọi trường đều tùy chọn, bỏ các trường không được sửa."""
    fields = {}
    for fname, info in model.model_fields.items():
        if fname in exclude:
            continue
        ann = info.annotation
        if info.metadata:
            ann = Annotated[(ann, *info.metadata)]
        fields[fname] = (Optional[ann], None)
    return create_model(name, __config__=ConfigDict(extra="forbid"), **fields)
