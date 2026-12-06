from datetime import date
from typing import Optional

from .common import OwnerRole, Strict, partial


class FacilityOwnerCreate(Strict):
    facility_id: int
    organization_id: Optional[int] = None   # chủ là tổ chức
    owner_user_id: Optional[int] = None     # chủ là cá nhân (phải có ít nhất 1 trong 2)
    role: OwnerRole
    from_date: Optional[date] = None
    to_date: Optional[date] = None


# Cơ sở của một liên kết không được đổi (muốn đổi thì xóa và tạo mới)
FacilityOwnerUpdate = partial(FacilityOwnerCreate, "FacilityOwnerUpdate", exclude=("facility_id",))


class FacilityOwnerOut(FacilityOwnerCreate):
    model_config = {"extra": "ignore"}
    facility_owner_id: int
