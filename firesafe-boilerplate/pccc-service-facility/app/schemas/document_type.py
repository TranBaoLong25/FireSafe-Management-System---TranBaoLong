from typing import Optional

from .common import Strict, Str50, Str255, partial


class DocumentTypeCreate(Strict):
    code: Str50
    name: Str255
    is_required: bool = False
    has_expiry: bool = False
    applicable_facility_types: Optional[list[int]] = None  # danh sách facility_type_id


DocumentTypeUpdate = partial(DocumentTypeCreate, "DocumentTypeUpdate")


class DocumentTypeOut(DocumentTypeCreate):
    model_config = {"extra": "ignore"}
    document_type_id: int
