from typing import Optional

from .document import DocumentOut
from .document_version import DocumentVersionOut
from .facility import FacilityOut
from .facility_contact import FacilityContactOut
from .facility_owner import FacilityOwnerOut
from .facility_type import FacilityTypeOut
from .fire_fighting_plan import FireFightingPlanOut
from .fire_safety_dossier import FireSafetyDossierOut


class FacilityDetail(FacilityOut):
    """Toàn cảnh một cơ sở: loại hình, chủ sở hữu, người liên hệ, hồ sơ, phương án."""
    facility_type: Optional[FacilityTypeOut] = None
    owners: list[FacilityOwnerOut] = []
    contacts: list[FacilityContactOut] = []
    dossiers: list[FireSafetyDossierOut] = []
    fire_fighting_plans: list[FireFightingPlanOut] = []


class FireSafetyDossierDetail(FireSafetyDossierOut):
    documents: list[DocumentOut] = []


class DocumentDetail(DocumentOut):
    versions: list[DocumentVersionOut] = []
