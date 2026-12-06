from app.errors import ConflictError
from app.models import FireSafetyDossier

from .base_service import BaseService


class FireSafetyDossierService(BaseService):
    """CRUD hồ sơ PCCC. Xóa hồ sơ xóa luôn các tài liệu trong đó; nếu có tài liệu
    đang được phương án chữa cháy đính kèm thì từ chối (409)."""
    model = FireSafetyDossier
    filter_fields = ("facility_id", "status")
    search_fields = ("dossier_no",)
    detail_relations = ("documents",)

    @classmethod
    def before_delete(cls, db, obj):
        for document in obj.documents:
            if document.fire_fighting_plans:
                raise ConflictError(
                    f"Không thể xóa hồ sơ: tài liệu '{document.title}' "
                    "đang được phương án chữa cháy đính kèm"
                )
