from .common import Strict, TeamRole, partial


class InspectionTeamMemberCreate(Strict):
    official_inspection_id: int
    user_id: int
    role: TeamRole


InspectionTeamMemberUpdate = partial(InspectionTeamMemberCreate, "InspectionTeamMemberUpdate")


class InspectionTeamMemberOut(InspectionTeamMemberCreate):
    model_config = {"extra": "ignore"}
    team_member_id: int
