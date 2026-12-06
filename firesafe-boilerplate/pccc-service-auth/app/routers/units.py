from fastapi import APIRouter
from firesafe_common import crud_router

from app.core.database import db
from app.core.deps import auth
from app.schemas.units import UnitIn

router = APIRouter()
router.include_router(crud_router(
    db, auth, path="/units", table="units", perm="unit", create=UnitIn,
    filterable=("parent_id", "level", "province_code", "district_code"), order_by=("code",), tags=["UC01 đơn vị"]))
