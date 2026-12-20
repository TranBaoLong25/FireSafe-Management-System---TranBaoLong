"""Kiểu dùng chung cho schema Pydantic (đồng thời là tài liệu Swagger)."""
from datetime import datetime, timezone
from typing import Annotated, Generic, Literal, Optional, TypeVar

from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints, create_model

T = TypeVar("T")

# ---- Giá trị enum (khớp với model) ---------------------------------------
InspectionKind = Literal["SELF", "OFFICIAL"]
AnswerType = Literal["YES_NO", "PASS_FAIL", "TEXT", "NUMBER"]
OverallResult = Literal["PASS", "FAIL", "CONDITIONAL_PASS"]
InspectionStatus = Literal[
    "DRAFT", "SUBMITTED", "RECEIVED", "PLANNED", "IN_PROGRESS", "COMPLETED", "CANCELLED"
]
PlanStatus = Literal[
    "DRAFT", "PENDING_APPROVAL", "APPROVED", "IN_PROGRESS", "COMPLETED", "CANCELLED"
]
PlanFacilityStatus = Literal["NOT_STARTED", "ASSIGNED", "INSPECTED", "CANCELLED"]
OfficialType = Literal["PERIODIC", "UNEXPECTED", "PLANNED", "AFTER_INCIDENT"]
TeamRole = Literal["LEADER", "MEMBER", "SECRETARY"]
ItemResult = Literal["PASS", "FAIL", "NOT_APPLICABLE"]
ReportStatus = Literal["DRAFT", "PARTIALLY_SIGNED", "SIGNED", "REFUSED", "SENT"]
SignerRole = Literal["OFFICER", "FACILITY"]
SignatureDecision = Literal["SIGNED", "REFUSED"]
ComparisonStatus = Literal[
    "MATCH", "SELF_PASS_OFFICIAL_FAIL", "SELF_FAIL_OFFICIAL_PASS", "OTHER_DIFFERENCE", "NO_SELF_RESULT"
]

# ---- Chuỗi có giới hạn độ dài (khớp độ dài cột) ---------------------------
Str50 = Annotated[str, StringConstraints(max_length=50)]
Str100 = Annotated[str, StringConstraints(max_length=100)]
Str150 = Annotated[str, StringConstraints(max_length=150)]
Str255 = Annotated[str, StringConstraints(max_length=255)]
Str500 = Annotated[str, StringConstraints(max_length=500)]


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
