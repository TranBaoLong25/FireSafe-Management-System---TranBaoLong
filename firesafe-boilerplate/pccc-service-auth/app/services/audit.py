import json

from sqlalchemy import text


def write(conn, action: str, *, user_id=None, resource_type="auth", resource_id=None, ip=None, request_id=None,
          old: dict | None = None, new: dict | None = None):
    """Ghi 1 dòng nhật ký (đăng nhập, đăng xuất, gán quyền...).
    Người thực hiện không có trong bảng users (vd token test) thì để trống user_id."""
    conn.execute(text("INSERT INTO audit_logs (user_id, action, resource_type, resource_id, ip_address, request_id, "
                      "old_value, new_value) "
                      "VALUES ((SELECT user_id FROM users WHERE user_id::text = :u), :a, :t, :r, :ip, :rq, "
                      "CAST(:old AS JSONB), CAST(:new AS JSONB))"),
                 {"u": None if user_id is None else str(user_id), "a": action, "t": resource_type,
                  "r": None if resource_id is None else str(resource_id), "ip": ip, "rq": request_id,
                  "old": None if old is None else json.dumps(old), "new": None if new is None else json.dumps(new)})
