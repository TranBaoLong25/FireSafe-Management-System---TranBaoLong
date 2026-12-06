from app.errors import ValidationError
from app.models import Document, FireFightingPlan

from .base_service import BaseService


class FireFightingPlanService(BaseService):
    """CRUD phương án chữa cháy. Tài liệu đính kèm phải thuộc hồ sơ của chính cơ sở."""
    model = FireFightingPlan
    filter_fields = ("facility_id", "plan_type", "document_id", "approved_by")

    @classmethod
    def validate(cls, db, merged, instance=None):
        document_id = merged.get("document_id")
        if document_id is None:
            return
        if instance is None or document_id != instance.document_id:
            document = db.get(Document, document_id)
            if document.dossier.facility_id != merged["facility_id"]:
                raise ValidationError(
                    "Dữ liệu không hợp lệ",
                    {"document_id": "Tài liệu không thuộc hồ sơ PCCC của cơ sở này"},
                )
