from app.models import InspectionTeamMember

from .base_service import BaseService


class InspectionTeamMemberService(BaseService):
    """CRUD thành viên đoàn kiểm tra.

    Trùng người trong một cuộc kiểm tra, hoặc có hơn một trưởng đoàn (PostgreSQL),
    sẽ bị CSDL chặn và trả 409.
    """
    model = InspectionTeamMember
    filter_fields = ("official_inspection_id", "user_id", "role")
