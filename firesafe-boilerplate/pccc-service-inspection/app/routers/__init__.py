from fastapi import APIRouter

from . import (
    inspection_plan_facilities,
    inspection_plans,
    inspection_reports,
    inspection_result_items,
    inspection_team_members,
    inspection_template_items,
    inspection_templates,
    inspections,
    official_inspections,
    self_inspections,
)

api_router = APIRouter()
for module in (
    inspection_templates,
    inspection_template_items,
    inspections,
    self_inspections,
    inspection_plans,
    inspection_plan_facilities,
    official_inspections,
    inspection_team_members,
    inspection_result_items,
    inspection_reports,
):
    api_router.include_router(module.router)
