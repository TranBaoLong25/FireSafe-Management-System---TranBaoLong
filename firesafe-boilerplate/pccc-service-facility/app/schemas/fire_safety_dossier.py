from datetime import datetime
from typing import Annotated, Optional

from pydantic import Field

from .common import DossierStatus, NaiveDateTime, Strict, Str100, partial


class FireSafetyDossierCreate(Strict):
    facility_id: int
    dossier_no: Optional[Str100] = None
    status: Optional[DossierStatus] = "incomplete"
    completeness_percent: Optional[Annotated[float, Field(ge=0, le=100)]] = 0
    last_reviewed_at: Optional[NaiveDateTime] = None


FireSafetyDossierUpdate = partial(FireSafetyDossierCreate, "FireSafetyDossierUpdate",
                                  exclude=("facility_id",))


class FireSafetyDossierOut(FireSafetyDossierCreate):
    model_config = {"extra": "ignore"}
    dossier_id: int
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None
    deleted_by: Optional[int] = None
