from typing import Optional

from .common import Strict, Str20, Str120, Str255, partial


class FacilityContactCreate(Strict):
    facility_id: int
    full_name: Str255
    position: Optional[Str255] = None
    phone: Optional[Str20] = None
    email: Optional[Str120] = None
    is_primary: bool = False


FacilityContactUpdate = partial(FacilityContactCreate, "FacilityContactUpdate",
                                exclude=("facility_id",))


class FacilityContactOut(FacilityContactCreate):
    model_config = {"extra": "ignore"}
    contact_id: int
