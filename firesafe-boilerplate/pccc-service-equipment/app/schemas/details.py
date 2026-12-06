from .equipment import EquipmentOut
from .equipment_certificate import EquipmentCertificateOut
from .equipment_type import EquipmentTypeOut


class EquipmentDetail(EquipmentOut):
    equipment_type: EquipmentTypeOut | None = None
    certificates: list[EquipmentCertificateOut] = []
