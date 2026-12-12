from app.errors import ValidationError
from app.models import InspectionTeamMember

from .base_service import BaseService


class InspectionTeamMemberService(BaseService):
    """CRUD thành viên đoàn kiểm tra.

    Mỗi cuộc kiểm tra có tối đa 1 trưởng đoàn (kiểm tra ở đây, chạy được trên mọi CSDL).
    Trùng người trong một cuộc kiểm tra sẽ bị CSDL chặn và trả 409.
    Cần đúng 1 trưởng đoàn thì mới start được cuộc kiểm tra.
    """
    model = InspectionTeamMember
    filter_fields = ("official_inspection_id", "user_id", "role")

    @classmethod
    def validate(cls, db, merged, instance=None):
        if merged.get("role") != "LEADER":
            return
        query = db.query(InspectionTeamMember).filter(
            InspectionTeamMember.official_inspection_id == merged["official_inspection_id"],
            InspectionTeamMember.role == "LEADER",
        )
        if instance is not None:
            query = query.filter(InspectionTeamMember.team_member_id != instance.team_member_id)
        if query.first() is not None:
            raise ValidationError(
                "Dữ liệu không hợp lệ", {"role": "Cuộc kiểm tra đã có trưởng đoàn"}
            )
