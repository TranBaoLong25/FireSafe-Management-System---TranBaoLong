"""Truy vấn hạn bảo dưỡng của thiết bị và hạn của giấy kiểm định (UC04, dùng cho cảnh báo UC10)."""
from datetime import date, timedelta
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.models import Equipment, EquipmentCertificate

from . import uc04_rules as rules


class DueService:
    """Chỉ đọc dữ liệu, không ghi gì vào CSDL."""

    @staticmethod
    def list_maintenance_due(
        db: Session, *, today: date, days: int, include_overdue: bool = True,
        facility_id: Optional[int] = None, status: Optional[str] = None,
        page: Optional[int] = None, limit: Optional[int] = None,
    ):
        """Thiết bị quá hạn hoặc sắp tới hạn bảo dưỡng trong `days` ngày tới.

        Sắp theo ngày bảo dưỡng tăng dần (quá hạn lâu nhất đứng đầu).
        Thiết bị chưa có ngày bảo dưỡng kế tiếp thì không nằm trong danh sách.
        Truyền page và limit để phân trang; bỏ trống để lấy hết (dùng cho tác vụ định kỳ).
        Trả về (danh sách dòng, tổng số).
        """
        query = (
            db.query(Equipment)
            .options(joinedload(Equipment.equipment_type))
            .filter(Equipment.next_maintenance_date.isnot(None))
            .filter(Equipment.next_maintenance_date <= today + timedelta(days=days))
        )
        if not include_overdue:
            query = query.filter(Equipment.next_maintenance_date >= today)
        if facility_id is not None:
            query = query.filter(Equipment.facility_id == facility_id)
        if status is not None:
            query = query.filter(Equipment.status == status)

        total = query.count()
        query = query.order_by(Equipment.next_maintenance_date.asc(), Equipment.equipment_id.asc())
        if page is not None and limit is not None:
            query = query.offset((page - 1) * limit).limit(limit)

        rows = []
        for e in query.all():
            due = e.next_maintenance_date
            rows.append({
                "equipment_id": e.equipment_id,
                "code": e.code,
                "name": e.name,
                "facility_id": e.facility_id,
                "equipment_type_id": e.equipment_type_id,
                "equipment_type_name": e.equipment_type.name if e.equipment_type else None,
                "status": e.status,
                "location_description": e.location_description,
                "next_maintenance_date": due,
                "days_left": rules.days_left(due, today),
                "state": rules.maintenance_state(due, today, days),
            })
        return rows, total

    @staticmethod
    def list_certificates_expiring(
        db: Session, *, today: date, days: int,
        facility_id: Optional[int] = None, status: Optional[str] = None,
    ):
        """Thiết bị có giấy kiểm định đã hết hạn hoặc hết hạn trong `days` ngày tới.

        Mỗi thiết bị chỉ xét giấy có ngày hết hạn MUỘN NHẤT: thiết bị đã gia hạn
        (có giấy mới còn hạn) thì giấy cũ hết hạn không bị cảnh báo.
        Thiết bị chưa có giấy kiểm định nào thì không nằm trong danh sách.
        """
        latest = (
            db.query(
                EquipmentCertificate.equipment_id.label("equipment_id"),
                func.max(EquipmentCertificate.expiry_date).label("expiry_date"),
            )
            .filter(EquipmentCertificate.expiry_date.isnot(None))
            .group_by(EquipmentCertificate.equipment_id)
            .subquery()
        )
        query = (
            db.query(Equipment, latest.c.expiry_date)
            .select_from(Equipment)
            .join(latest, latest.c.equipment_id == Equipment.equipment_id)
            .filter(latest.c.expiry_date <= today + timedelta(days=days))
        )
        if facility_id is not None:
            query = query.filter(Equipment.facility_id == facility_id)
        if status is not None:
            query = query.filter(Equipment.status == status)

        found = query.order_by(latest.c.expiry_date.asc(), Equipment.equipment_id.asc()).all()
        if not found:
            return []

        # Lấy số giấy ứng với ngày hết hạn muộn nhất (cùng ngày thì lấy giấy tạo sau cùng)
        ids = [equipment.equipment_id for equipment, _ in found]
        certificates = (
            db.query(EquipmentCertificate)
            .filter(EquipmentCertificate.equipment_id.in_(ids))
            .order_by(EquipmentCertificate.certificate_id.asc())
            .all()
        )
        number = {(c.equipment_id, c.expiry_date): c.certificate_no for c in certificates}

        rows = []
        for equipment, expiry in found:
            rows.append({
                "equipment_id": equipment.equipment_id,
                "code": equipment.code,
                "name": equipment.name,
                "facility_id": equipment.facility_id,
                "certificate_no": number.get((equipment.equipment_id, expiry)),
                "expiry_date": expiry,
                "days_left": rules.days_left(expiry, today),
                "state": rules.certificate_state(expiry, today, days),
            })
        return rows
