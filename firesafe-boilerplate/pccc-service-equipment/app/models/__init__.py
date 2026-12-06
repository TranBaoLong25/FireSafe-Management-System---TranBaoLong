# Import đủ 7 model để SQLAlchemy resolve được các relationship dạng chuỗi
from .equipment_type import EquipmentType
from .equipment import Equipment
from .equipment_maintenance import EquipmentMaintenance
from .equipment_certificate import EquipmentCertificate
from .safety_condition import SafetyCondition
from .facility_safety_condition import FacilitySafetyCondition
from .water_source import WaterSource

__all__ = [
    "EquipmentType",
    "Equipment",
    "EquipmentMaintenance",
    "EquipmentCertificate",
    "SafetyCondition",
    "FacilitySafetyCondition",
    "WaterSource",
]