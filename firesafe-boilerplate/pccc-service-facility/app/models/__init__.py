# Import đủ 11 model để SQLAlchemy resolve được các relationship dạng chuỗi
from .facility_type import FacilityType
from .facility import Facility
from .organization import Organization
from .facility_owner import FacilityOwner
from .facility_contact import FacilityContact
from .fire_safety_dossier import FireSafetyDossier
from .document_type import DocumentType
from .document import Document
from .document_version import DocumentVersion
from .fire_fighting_plan import FireFightingPlan
from .audit_log import AuditLog

__all__ = [
    "FacilityType", "Facility", "Organization", "FacilityOwner", "FacilityContact",
    "FireSafetyDossier", "DocumentType", "Document", "DocumentVersion", "FireFightingPlan", "AuditLog",
]
