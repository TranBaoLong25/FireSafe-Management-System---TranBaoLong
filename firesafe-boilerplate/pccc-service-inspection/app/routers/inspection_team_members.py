from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_permission
from app.database import get_db
from app.schemas.common import Page, TeamRole
from app.schemas.inspection_team_member import (
    InspectionTeamMemberCreate, InspectionTeamMemberOut, InspectionTeamMemberUpdate,
)
from app.services import InspectionTeamMemberService

from .common import ListParams, add_crud_routes

READ, WRITE = "inspection:read", "inspection:write"
router = APIRouter(prefix="/inspection-team-members", tags=["Đoàn kiểm tra"])


@router.get("", response_model=Page[InspectionTeamMemberOut],
            summary="Danh sách thành viên đoàn kiểm tra",
            dependencies=[Depends(require_permission(READ))])
def list_team_members(
    params: ListParams = Depends(),
    official_inspection_id: Optional[int] = None,
    user_id: Optional[int] = None,
    role: Optional[TeamRole] = None,
    db: Session = Depends(get_db),
):
    return params.run(InspectionTeamMemberService, db,
                      official_inspection_id=official_inspection_id, user_id=user_id, role=role)


add_crud_routes(router, InspectionTeamMemberService, read=READ, write=WRITE,
                out=InspectionTeamMemberOut, create=InspectionTeamMemberCreate,
                update=InspectionTeamMemberUpdate)
