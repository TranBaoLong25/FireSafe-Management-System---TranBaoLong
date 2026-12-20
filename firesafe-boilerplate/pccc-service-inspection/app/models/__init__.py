# Import đủ 11 model để SQLAlchemy resolve được các relationship dạng chuỗi
from .inspection_template import InspectionTemplate
from .inspection_template_item import InspectionTemplateItem
from .inspection import Inspection
from .self_inspection import SelfInspection
from .inspection_plan import InspectionPlan
from .inspection_plan_facility import InspectionPlanFacility
from .official_inspection import OfficialInspection
from .inspection_team_member import InspectionTeamMember
from .inspection_result_item import InspectionResultItem
from .inspection_report import InspectionReport
from .inspection_report_signature import InspectionReportSignature

__all__ = [
    "InspectionTemplate",
    "InspectionTemplateItem",
    "Inspection",
    "SelfInspection",
    "InspectionPlan",
    "InspectionPlanFacility",
    "OfficialInspection",
    "InspectionTeamMember",
    "InspectionResultItem",
    "InspectionReport",
    "InspectionReportSignature",
]
