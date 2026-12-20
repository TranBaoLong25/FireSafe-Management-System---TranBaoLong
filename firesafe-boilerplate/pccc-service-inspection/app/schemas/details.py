from typing import Optional

from .inspection import InspectionOut
from .inspection_plan import InspectionPlanOut
from .inspection_plan_facility import InspectionPlanFacilityOut
from .inspection_report import InspectionReportOut
from .inspection_result_item import InspectionResultItemOut
from .inspection_team_member import InspectionTeamMemberOut
from .inspection_template import InspectionTemplateOut
from .inspection_template_item import InspectionTemplateItemOut
from .official_inspection import OfficialInspectionOut
from .report_signature import InspectionReportSignatureOut
from .self_inspection import SelfInspectionOut


class InspectionTemplateDetail(InspectionTemplateOut):
    items: list[InspectionTemplateItemOut] = []


class InspectionDetail(InspectionOut):
    self_inspection: Optional[SelfInspectionOut] = None
    official_inspection: Optional[OfficialInspectionOut] = None
    result_items: list[InspectionResultItemOut] = []


class SelfInspectionDetail(SelfInspectionOut):
    inspection: Optional[InspectionOut] = None


class InspectionPlanDetail(InspectionPlanOut):
    facilities: list[InspectionPlanFacilityOut] = []


class OfficialInspectionDetail(OfficialInspectionOut):
    inspection: Optional[InspectionOut] = None
    team_members: list[InspectionTeamMemberOut] = []
    report: Optional[InspectionReportOut] = None


class InspectionReportDetail(InspectionReportOut):
    signatures: list[InspectionReportSignatureOut] = []
