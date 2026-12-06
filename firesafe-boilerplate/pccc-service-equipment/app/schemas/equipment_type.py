from typing import Optional

from .common import EquipmentGroup, PositiveInt, Str50, Str255, Strict, partial


class EquipmentTypeCreate(Strict):
    code: Str50
    name: Str255
    category: EquipmentGroup
    maintenance_cycle_days: Optional[PositiveInt] = None
    standard_ref: Optional[Str255] = None


EquipmentTypeUpdate = partial(EquipmentTypeCreate, "EquipmentTypeUpdate")


class EquipmentTypeOut(EquipmentTypeCreate):
    model_config = {"extra": "ignore"}
    equipment_type_id: int
