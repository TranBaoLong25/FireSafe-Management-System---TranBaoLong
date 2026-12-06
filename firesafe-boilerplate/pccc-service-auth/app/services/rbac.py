from firesafe_common import AppError
from sqlalchemy import text

from app.services import audit


def permissions_of(conn, role_id) -> list[str]:
    if conn.execute(text("SELECT 1 FROM roles WHERE role_id = :r"), {"r": role_id}).first() is None:
        raise AppError.not_found("Không tìm thấy vai trò")
    return list(conn.execute(text("SELECT p.code FROM role_permissions JOIN permissions p USING (permission_id) "
                                  "WHERE role_id = :r ORDER BY 1"), {"r": role_id}).scalars())


def set_permissions(conn, role_id, codes: list[str], actor) -> list[str]:
    """Thay toàn bộ quyền của vai trò bằng danh sách mới."""
    permissions_of(conn, role_id)  # kiểm tra vai trò tồn tại
    codes = sorted(set(codes))
    found = conn.execute(text("SELECT code, permission_id FROM permissions WHERE code = ANY(:c)"),
                         {"c": codes}).all()
    missing = sorted(set(codes) - {r.code for r in found})
    if missing:
        raise AppError.bad_request("Có mã quyền không tồn tại", [{"field": "permission_codes", "message": m}
                                                                  for m in missing])
    conn.execute(text("DELETE FROM role_permissions WHERE role_id = :r"), {"r": role_id})
    for r in found:
        conn.execute(text("INSERT INTO role_permissions (role_id, permission_id) VALUES (:r, :p)"),
                     {"r": role_id, "p": r.permission_id})
    audit.write(conn, "ROLE_PERMISSIONS_SET", user_id=actor.id or None, resource_type="role", resource_id=role_id)
    return codes
