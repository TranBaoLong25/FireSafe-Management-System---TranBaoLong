"""Body của các API chuyển trạng thái."""
from typing import Optional

from pydantic import field_validator

from .common import OverallResult, Str150, Str255, Str500, Strict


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


class OfficerSignBody(Strict):
    """Cán bộ ký biên bản. Người ký lấy từ token; các trường dưới đây đều tùy chọn."""
    signer_name: Optional[Str255] = None
    signer_position: Optional[Str150] = None
    signed_file_url: Optional[Str500] = None  # bản scan có chữ ký
    note: Optional[str] = None


class FacilitySignBody(Strict):
    """Đại diện cơ sở ký xác nhận."""
    signer_name: Str255
    signer_position: Optional[Str150] = None
    signed_file_url: Optional[Str500] = None
    note: Optional[str] = None

    @field_validator("signer_name")
    @classmethod
    def check_name(cls, value: str) -> str:
        return _not_blank(value)


class FacilityRefuseBody(Strict):
    """Đại diện cơ sở từ chối ký: bắt buộc có lý do và ít nhất 1 ảnh minh chứng."""
    signer_name: Str255
    signer_position: Optional[Str150] = None
    refusal_reason: str
    evidence_urls: list[str]

    @field_validator("signer_name", "refusal_reason")
    @classmethod
    def check_text(cls, value: str) -> str:
        return _not_blank(value)

    @field_validator("evidence_urls")
    @classmethod
    def check_evidence(cls, value: list[str]) -> list[str]:
        cleaned = [u.strip() for u in value if isinstance(u, str) and u.strip()]
        if not cleaned:
            raise ValueError("Phải có ít nhất 1 ảnh minh chứng")
        return cleaned
