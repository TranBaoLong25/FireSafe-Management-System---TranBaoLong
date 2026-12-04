"""UC07.01–07.03: kiến nghị khắc phục, luồng 6 trạng thái, gia hạn có lịch sử."""
from datetime import date, datetime, timedelta, timezone

from firesafe_common import AppError
from psycopg.types.json import Jsonb
from sqlalchemy import text

VN = timezone(timedelta(hours=7))  # Việt Nam không đổi giờ theo mùa
TODAY_SQL = "(now() AT TIME ZONE 'Asia/Ho_Chi_Minh')::date"


def today() -> date:
    return datetime.now(VN).date()


def mark_overdue(conn) -> None:
    """Kiến nghị đang chờ khắc phục mà quá thời hạn thì chuyển QUÁ_HẠN (chạy trước mỗi lần đọc / đổi trạng thái)."""
    conn.execute(text(f"UPDATE recommendations SET status = 'QUÁ_HẠN' "
                      f"WHERE status = 'CHỜ_KHẮC_PHỤC' AND deadline < {TODAY_SQL}"))


def _not_before_today(d: date, field: str) -> None:
    if d < today():
        raise AppError.bad_request("Thời hạn không được trước hôm nay", [{"field": field, "message": "trước hôm nay"}])


def _get(conn, rec_id) -> dict:
    mark_overdue(conn)
    row = conn.execute(text("SELECT * FROM recommendations WHERE recommendation_id = :id FOR UPDATE"),
                       {"id": rec_id}).mappings().first()
    if row is None:
        raise AppError.not_found("Không tìm thấy kiến nghị")
    return dict(row)


def _require_status(rec: dict, *allowed: str) -> None:
    if rec["status"] not in allowed:
        raise AppError.conflict(f"Kiến nghị đang ở trạng thái {rec['status']}, không thực hiện được thao tác này",
                                "INVALID_STATUS")


def _set(conn, rec_id, **values) -> dict:
    sets = ", ".join(f"{k} = :{k}" for k in values)
    return dict(conn.execute(text(f"UPDATE recommendations SET {sets} WHERE recommendation_id = :id RETURNING *"),
                             {**values, "id": rec_id}).mappings().one())


def create(conn, finding_id, body, user) -> dict:
    _not_before_today(body.deadline, "deadline")
    if conn.execute(text("SELECT 1 FROM findings WHERE finding_id = :id"), {"id": finding_id}).first() is None:
        raise AppError.not_found("Không tìm thấy tồn tại")
    return dict(conn.execute(text(
        "INSERT INTO recommendations (finding_id, content, deadline, created_by) "
        "VALUES (:f, :c, :d, :u) RETURNING *"),
        {"f": finding_id, "c": body.content, "d": body.deadline, "u": user.id or None}).mappings().one())


def send(conn, rec_id) -> dict:
    """Gửi kiến nghị cho cơ sở: MỚI_GHI_NHẬN → CHỜ_KHẮC_PHỤC."""
    rec = _get(conn, rec_id)
    _require_status(rec, "MỚI_GHI_NHẬN")
    _not_before_today(rec["deadline"], "deadline")
    return _set(conn, rec_id, status="CHỜ_KHẮC_PHỤC")


def report_done(conn, rec_id, body) -> dict:
    """Cơ sở báo đã khắc phục: CHỜ_KHẮC_PHỤC / QUÁ_HẠN → CHỜ_XÁC_MINH."""
    rec = _get(conn, rec_id)
    _require_status(rec, "CHỜ_KHẮC_PHỤC", "QUÁ_HẠN")
    return _set(conn, rec_id, status="CHỜ_XÁC_MINH", result_note=body.result_note,
                evidence_urls=Jsonb(body.evidence_urls))


def verify(conn, rec_id, body, user) -> dict:
    """Cán bộ xác minh: đạt → ĐÃ_KHẮC_PHỤC; chưa đạt → quay lại CHỜ_KHẮC_PHỤC (hết hạn thì thành QUÁ_HẠN)."""
    rec = _get(conn, rec_id)
    _require_status(rec, "CHỜ_XÁC_MINH")
    if body.passed:
        return _set(conn, rec_id, status="ĐÃ_KHẮC_PHỤC", verified_by=user.id or None, verified_at=datetime.now(VN))
    status = "QUÁ_HẠN" if rec["deadline"] < today() else "CHỜ_KHẮC_PHỤC"
    return _set(conn, rec_id, status=status)


def extend(conn, rec_id, body, user) -> dict:
    """Gia hạn: hạn mới phải sau hạn cũ và không trước hôm nay; lưu lịch sử kèm lý do."""
    rec = _get(conn, rec_id)
    _require_status(rec, "MỚI_GHI_NHẬN", "CHỜ_KHẮC_PHỤC", "QUÁ_HẠN")
    if body.new_deadline <= rec["deadline"]:
        raise AppError.bad_request("Hạn mới phải sau hạn cũ", [{"field": "new_deadline", "message": "không sau hạn cũ"}])
    _not_before_today(body.new_deadline, "new_deadline")
    conn.execute(text("INSERT INTO recommendation_extensions (recommendation_id, old_deadline, new_deadline, reason, "
                      "extended_by) VALUES (:r, :o, :n, :reason, :u)"),
                 {"r": rec_id, "o": rec["deadline"], "n": body.new_deadline, "reason": body.reason,
                  "u": user.id or None})
    status = "CHỜ_KHẮC_PHỤC" if rec["status"] == "QUÁ_HẠN" else rec["status"]
    return _set(conn, rec_id, deadline=body.new_deadline, status=status)


def escalate(conn, rec_id, body) -> dict:
    """Không khắc phục: CHỜ_KHẮC_PHỤC / QUÁ_HẠN → CHUYỂN_XỬ_LÝ_VI_PHẠM, tạo vi phạm gắn với tồn tại."""
    rec = _get(conn, rec_id)
    _require_status(rec, "CHỜ_KHẮC_PHỤC", "QUÁ_HẠN")
    v = conn.execute(text(
        "INSERT INTO violations (code, facility_id, finding_id, violation_type, description, legal_basis, severity) "
        "SELECT :code, f.facility_id, f.finding_id, :vtype, :content, :basis, f.severity "
        "FROM findings f WHERE f.finding_id = :fid RETURNING violation_id"),
        {"code": body.violation_code, "vtype": body.violation_type, "content": rec["content"],
         "basis": body.legal_basis, "fid": rec["finding_id"]}).scalar_one()
    return _set(conn, rec_id, status="CHUYỂN_XỬ_LÝ_VI_PHẠM", violation_id=v)


def extensions(conn, rec_id) -> list[dict]:
    _get(conn, rec_id)
    rows = conn.execute(text("SELECT * FROM recommendation_extensions WHERE recommendation_id = :id "
                             "ORDER BY extended_at"), {"id": rec_id}).mappings().all()
    return [dict(r) for r in rows]
