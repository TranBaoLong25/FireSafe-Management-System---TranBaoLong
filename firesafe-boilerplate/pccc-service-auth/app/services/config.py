"""UC01.08 – cấu hình hệ thống. Đọc thẳng từ CSDL mỗi lần dùng nên sửa xong có hiệu lực ngay."""
from sqlalchemy import text

from app.services import audit

COLS = "max_failed_logins, lock_minutes, idle_minutes"


def get(conn, lock: bool = False) -> dict:
    return dict(conn.execute(text(f"SELECT {COLS} FROM system_config" + (" FOR UPDATE" if lock else ""))).mappings().one())


def update(conn, body, actor, ip) -> dict:
    old, new = get(conn, lock=True), body.model_dump()
    changed = [k for k in new if new[k] != old[k]]
    if changed:
        conn.execute(text("UPDATE system_config SET max_failed_logins = :max_failed_logins, "
                          "lock_minutes = :lock_minutes, idle_minutes = :idle_minutes"), new)
        audit.write(conn, "CONFIG_UPDATE", user_id=actor.id or None, resource_type="system_config", ip=ip,
                    old={k: old[k] for k in changed}, new={k: new[k] for k in changed})
    return new
