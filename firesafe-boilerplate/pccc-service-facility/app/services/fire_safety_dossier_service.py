from app.errors import ConflictError
from app.models import FireSafetyDossier

from . import access
from .base_service import BaseService


class FireSafetyDossierService(BaseService):
    """CRUD hồ sơ PCCC. Xóa mềm (tài liệu trong hồ sơ ẩn theo); nếu có tài liệu
    đang được phương án chữa cháy đính kèm thì từ chối (409). Có ghi nhật ký."""
    model = FireSafetyDossier
    soft_delete = True
    audit_entity = "dossier"
    parent_checks = {"facility_id": access.can_access_facility}
    filter_fields = ("facility_id", "status")
    search_fields = ("dossier_no",)
    detail_relations = ("documents",)

    @classmethod
    def access_conditions(cls, actor, trash=False):
        return access.dossier_conditions(actor, trash)

    @classmethod
    def facility_id_of(cls, db, obj):
        return obj.facility_id

    @classmethod
    def before_delete(cls, db, obj):
        for document in obj.documents:
            if document.fire_fighting_plans:
                raise ConflictError(
                    f"Không thể xóa hồ sơ: tài liệu '{document.title}' "
                    "đang được phương án chữa cháy đính kèm"
                )
