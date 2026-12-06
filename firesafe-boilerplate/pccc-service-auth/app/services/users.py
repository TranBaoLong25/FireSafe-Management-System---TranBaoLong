from firesafe_common import AppError
from sqlalchemy import text

from app.core.security import hash_password
from app.services import audit

PUBLIC = ("user_id, username, full_name, email, phone, id_number, unit_id, status, last_login_at, "
          "failed_login_count, locked_until, created_at, updated_at")


def create(conn, body, actor) -> dict:
    data = body.model_dump(exclude={"password"})
    row = conn.execute(text(
        "INSERT INTO users (username, password_hash, full_name, email, phone, id_number, unit_id, status) "
        "VALUES (:username, :pw, :full_name, :email, :phone, :id_number, :unit_id, :status) "
        f"RETURNING {PUBLIC}"), {**data, "pw": hash_password(body.password)}).mappings().one()
    audit.write(conn, "USER_CREATE", user_id=actor.id or None, resource_type="user", resource_id=row["user_id"])
    return dict(row)


def unlock(conn, user_id, actor) -> dict:
    row = conn.execute(text(f"UPDATE users SET failed_login_count = 0, locked_until = NULL, status = 'ACTIVE' "
                            f"WHERE user_id = :u RETURNING {PUBLIC}"), {"u": user_id}).mappings().first()
    if row is None:
        raise AppError.not_found()
    audit.write(conn, "USER_UNLOCK", user_id=actor.id or None, resource_type="user", resource_id=user_id)
    return dict(row)


def roles_of(conn, user_id) -> list[dict]:
    rows = conn.execute(text("SELECT ur.user_role_id, r.role_id, r.code, r.name, ur.scope_type, ur.scope_id, "
                             "ur.assigned_at FROM user_roles ur JOIN roles r USING (role_id) "
                             "WHERE ur.user_id = :u ORDER BY r.code"), {"u": user_id}).mappings().all()
    return [dict(r) for r in rows]


def assign_role(conn, user_id, body, actor) -> list[dict]:
    if conn.execute(text("SELECT 1 FROM users WHERE user_id = :u"), {"u": user_id}).first() is None:
        raise AppError.not_found("Không tìm thấy người dùng")
    role_id = conn.execute(text("SELECT role_id FROM roles WHERE code = :c"), {"c": body.role_code}).scalar()
    if role_id is None:
        raise AppError.bad_request("Vai trò không tồn tại", [{"field": "role_code", "message": "không tồn tại"}])
    if (body.scope_type is None) != (body.scope_id is None):
        raise AppError.bad_request("scope_type và scope_id phải đi cùng nhau")
    conn.execute(text("INSERT INTO user_roles (user_id, role_id, scope_type, scope_id, assigned_by) "
                      "VALUES (:u, :r, :st, :si, :by)"),
                 {"u": user_id, "r": role_id, "st": body.scope_type, "si": body.scope_id, "by": actor.id or None})
    audit.write(conn, "ROLE_ASSIGN", user_id=actor.id or None, resource_type="user", resource_id=user_id)
    return roles_of(conn, user_id)


def remove_role(conn, user_id, user_role_id, actor) -> None:
    n = conn.execute(text("DELETE FROM user_roles WHERE user_role_id = :id AND user_id = :u"),
                     {"id": user_role_id, "u": user_id}).rowcount
    if not n:
        raise AppError.not_found()
    audit.write(conn, "ROLE_REVOKE", user_id=actor.id or None, resource_type="user", resource_id=user_id)
