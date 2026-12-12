"""Body của các API chuyển trạng thái."""
from typing import Optional

from pydantic import field_validator

from .common import OverallResult, Str255, Str500, Strict


def _not_blank(value: str) -> str:
    if not value.strip():
        raise ValueError("Không được để trống")
    return value.strip()


class ReasonBody(Strict):
    """Dùng cho hủy kế hoạch, hủy cuộc kiểm tra."""
    reason: str

    @field_validator("reason")
    @classmethod
    def check_reason(cls, value: str) -> str:
        return _not_blank(value)


class CompleteBody(Strict):
    """Kết thúc cuộc kiểm tra."""
    overall_result: OverallResult


class SignBody(Strict):
    """Ký biên bản."""
    signed_file_url: Str500
    facility_representative: Optional[Str255] = None

    @field_validator("signed_file_url")
    @classmethod
    def check_url(cls, value: str) -> str:
        return _not_blank(value)
