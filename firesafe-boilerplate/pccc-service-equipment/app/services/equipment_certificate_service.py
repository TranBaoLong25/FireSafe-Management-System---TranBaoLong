from app.errors import ValidationError
from app.models import EquipmentCertificate

from .base_service import BaseService


class EquipmentCertificateService(BaseService):
    """CRUD giấy kiểm định của thiết bị."""
    model = EquipmentCertificate
    filter_fields = ("equipment_id", "certificate_no")
    range_fields = ("expiry_date",)
    search_fields = ("certificate_no", "issuing_body")
    default_sort = ["-expiry_date", "-certificate_id"]

    @classmethod
    def validate(cls, db, merged, instance=None):
        issued, expiry = merged.get("issued_date"), merged.get("expiry_date")
        if issued and expiry and expiry < issued:
            raise ValidationError(
                "Dữ liệu không hợp lệ",
                {"expiry_date": "Không được trước ngày cấp"},
            )
