"""Quy tắc thuần của UC04 (không đụng CSDL): phân loại hạn, kết luận đánh giá, nội dung cảnh báo.

Tách riêng để service và tác vụ định kỳ dùng chung một cách tính, và để kiểm thử nhanh.
Module này chỉ dùng thư viện chuẩn của Python.
"""
from datetime import date
from typing import Optional

# ---- Hạn bảo dưỡng của thiết bị ----------------------------------------------
OVERDUE = "OVERDUE"      # đã quá hạn bảo dưỡng
DUE_SOON = "DUE_SOON"    # sắp tới hạn (nằm trong số ngày cảnh báo)

# ---- Hạn của giấy kiểm định ---------------------------------------------------
EXPIRED = "EXPIRED"      # đã hết hạn
EXPIRING = "EXPIRING"    # sắp hết hạn

# ---- Loại cảnh báo gửi sang UC10 ----------------------------------------------
MAINTENANCE_OVERDUE = "MAINTENANCE_OVERDUE"
MAINTENANCE_DUE_SOON = "MAINTENANCE_DUE_SOON"
CERTIFICATE_EXPIRED = "CERTIFICATE_EXPIRED"
CERTIFICATE_EXPIRING = "CERTIFICATE_EXPIRING"
ALERT_TYPES = (
    MAINTENANCE_OVERDUE, MAINTENANCE_DUE_SOON, CERTIFICATE_EXPIRED, CERTIFICATE_EXPIRING,
)

# Đã quá hạn thì mức cao, sắp tới hạn thì mức trung bình
SEVERITY = {
    MAINTENANCE_OVERDUE: "HIGH",
    CERTIFICATE_EXPIRED: "HIGH",
    MAINTENANCE_DUE_SOON: "MEDIUM",
    CERTIFICATE_EXPIRING: "MEDIUM",
}


def days_left(due: date, today: date) -> int:
    """Số ngày còn lại tới hạn. Âm = đã quá hạn bấy nhiêu ngày; 0 = đến hạn hôm nay."""
    return (due - today).days


def _classify(due: date, today: date, warn_days: int, late: str, soon: str) -> Optional[str]:
    left = days_left(due, today)
    if left < 0:
        return late
    if left <= warn_days:
        return soon
    return None


def maintenance_state(due: date, today: date, warn_days: int) -> Optional[str]:
    """OVERDUE nếu quá hạn, DUE_SOON nếu còn <= warn_days ngày, ngược lại None."""
    return _classify(due, today, warn_days, OVERDUE, DUE_SOON)


def certificate_state(expiry: date, today: date, warn_days: int) -> Optional[str]:
    """EXPIRED nếu hết hạn, EXPIRING nếu còn <= warn_days ngày, ngược lại None."""
    return _classify(expiry, today, warn_days, EXPIRED, EXPIRING)


def overall_result(passed: int, failed: int, total: int) -> str:
    """Kết luận chung của cơ sở theo các điều kiện an toàn:
      - FAIL: có ít nhất một điều kiện không đạt;
      - PASS: có điều kiện và tất cả đều đạt;
      - INCOMPLETE: chưa đánh giá đủ (hoặc chưa có điều kiện nào)."""
    if failed > 0:
        return "FAIL"
    if total > 0 and passed == total:
        return "PASS"
    return "INCOMPLETE"


# ---- Nội dung cảnh báo ---------------------------------------------------------
def _alert(alert_type: str, row: dict, due: date, left: int, message: str,
           certificate_no: Optional[str] = None) -> dict:
    return {
        "type": alert_type,
        "severity": SEVERITY[alert_type],
        "facility_id": row["facility_id"],
        "equipment_id": row["equipment_id"],
        "equipment_code": row["code"],
        "equipment_name": row["name"],
        "certificate_no": certificate_no,
        "due_date": due.isoformat(),
        "days_left": left,
        "message": message,
    }


def maintenance_alert(row: dict) -> dict:
    """Cảnh báo bảo dưỡng từ một dòng của DueService.list_maintenance_due."""
    due, left = row["next_maintenance_date"], row["days_left"]
    who = f"Thiết bị {row['code']} ({row['name']})"
    if row["state"] == OVERDUE:
        return _alert(MAINTENANCE_OVERDUE, row, due, left,
                      f"{who} đã quá hạn bảo dưỡng {-left} ngày (hạn {due.isoformat()})")
    if left == 0:
        text = f"{who} đến hạn bảo dưỡng hôm nay ({due.isoformat()})"
    else:
        text = f"{who} còn {left} ngày đến hạn bảo dưỡng (hạn {due.isoformat()})"
    return _alert(MAINTENANCE_DUE_SOON, row, due, left, text)


def certificate_alert(row: dict) -> dict:
    """Cảnh báo kiểm định từ một dòng của DueService.list_certificates_expiring."""
    due, left = row["expiry_date"], row["days_left"]
    cert = row.get("certificate_no") or "(không rõ số)"
    who = f"Giấy kiểm định {cert} của thiết bị {row['code']} ({row['name']})"
    if row["state"] == EXPIRED:
        return _alert(CERTIFICATE_EXPIRED, row, due, left,
                      f"{who} đã hết hạn {-left} ngày (hạn {due.isoformat()})",
                      row.get("certificate_no"))
    if left == 0:
        text = f"{who} hết hạn hôm nay ({due.isoformat()})"
    else:
        text = f"{who} còn {left} ngày hết hạn (hạn {due.isoformat()})"
    return _alert(CERTIFICATE_EXPIRING, row, due, left, text, row.get("certificate_no"))
