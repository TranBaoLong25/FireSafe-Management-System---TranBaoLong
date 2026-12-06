from fastapi import APIRouter

from . import (
    equipment,
    equipment_certificates,
    equipment_maintenances,
    equipment_types,
    facility_safety_conditions,
    safety_conditions,
    water_sources,
)

api_router = APIRouter()
for module in (
    equipment_types,
    equipment,
    equipment_maintenances,
    equipment_certificates,
    safety_conditions,
    facility_safety_conditions,
    water_sources,
):
    api_router.include_router(module.router)