from fastapi import APIRouter

from . import (
    audit_logs,
    document_types,
    document_versions,
    documents,
    dossiers,
    facilities,
    facility_contacts,
    facility_owners,
    facility_types,
    fire_fighting_plans,
    organizations,
)

api_router = APIRouter()
for module in (
    audit_logs,
    facility_types,
    facilities,
    organizations,
    facility_owners,
    facility_contacts,
    dossiers,
    document_types,
    documents,
    document_versions,
    fire_fighting_plans,
):
    api_router.include_router(module.router)
