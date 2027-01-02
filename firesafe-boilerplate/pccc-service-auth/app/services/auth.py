"""UC01 – đăng nhập, refresh token, đăng xuất, khóa tài khoản khi sai nhiều lần."""
from datetime import datetime, timezone

from firesafe_common import AppError, make_token
from sqlalchemy import text

from app.core.config import settings
from app.core.database import db
from app.core.security import hash_password, hash_token, new_refresh_token, verify_password
from app.services import audit, config

BAD_LOGIN = "Sai tên đăng nhập hoặc mật khẩu"


def roles_and_permissions(conn, user_id) -> tuple[list[str], list[str]]:
    roles = conn.execute(text("SELECT DISTINCT r.code FROM user_roles ur JOIN roles r USING (role_id) "
                              "WHERE ur.user_id = :u ORDER BY 1"), {"u": user_id}).scalars().all()
    perms = conn.execute(text("SELECT DISTINCT p.code FROM user_roles ur JOIN role_permissions rp USING (role_id) "
                              "JOIN permissions p USING (permission_id) WHERE ur.user_id = :u ORDER BY 1"),
                         {"u": user_id}).scalars().all()
    return list(roles), list(perms)


def _issue_tokens(conn, user, meta) -> dict:
    roles, perms = roles_and_permissions(conn, user["user_id"])
    access = make_token(settings.jwt_secret, sub=str(user["user_id"]), username=user["username"],
                        roles=roles, permissions=perms, minutes=settings.access_token_minutes)
    refresh = new_refresh_token()
    conn.execute(text("INSERT INTO refresh_tokens (user_id, token_hash, expires_at, device_info, ip_address) "
                      "VALUES (:u, :h, now() + make_interval(days => :d), :dev, :ip)"),
                 {"u": user["user_id"], "h": hash_token(refresh), "d": settings.refresh_token_days,
                  "dev": (meta.get("device") or "")[:255], "ip": meta.get("ip")})
    return {"access_token": access, "refresh_token": refresh, "token_type": "bearer",
            "expires_in": settings.access_token_minutes * 60, "roles": roles, "permissions": perms}


def _login(c, username: str, password: str, meta: dict):
    user = c.execute(text("SELECT * FROM users WHERE username = :n FOR UPDATE"), {"n": username}).mappings().first()
    if user is None:
        audit.write(c, "LOGIN_FAILED", resource_id=username, ip=meta.get("ip"))
        return AppError.unauthorized(BAD_LOGIN)
    now = datetime.now(timezone.utc)
    locked = user["locked_until"] is not None and user["locked_until"] > now
    if user["status"] != "ACTIVE" or locked:
        audit.write(c, "LOGIN_FAILED", user_id=user["user_id"], ip=meta.get("ip"))
        return AppError(423, "LOCKED", "Tài khoản đang bị khóa hoặc ngừng hoạt động")
    if not verify_password(password, user["password_hash"]):
        cfg = config.get(c)
        expired = user["locked_until"] is not None  # hết hạn khóa thì đếm lại từ đầu
        failed = (0 if expired else user["failed_login_count"]) + 1
        c.execute(text("UPDATE users SET failed_login_count = :f, locked_until = CASE WHEN :f >= :max "
                       "THEN now() + make_interval(mins => :m) END WHERE user_id = :u"),
                  {"f": failed, "max": cfg["max_failed_logins"], "m": cfg["lock_minutes"], "u": user["user_id"]})
        audit.write(c, "LOGIN_FAILED", user_id=user["user_id"], ip=meta.get("ip"))
        return AppError.unauthorized(BAD_LOGIN)
    c.execute(text("UPDATE users SET failed_login_count = 0, locked_until = NULL, last_login_at = now() "
                   "WHERE user_id = :u"), {"u": user["user_id"]})
    tokens = _issue_tokens(c, user, meta)
    audit.write(c, "LOGIN_SUCCESS", user_id=user["user_id"], ip=meta.get("ip"))
    return tokens


def login(username: str, password: str, meta: dict) -> dict:
    # Transaction riêng và luôn COMMIT: lần đăng nhập sai vẫn phải lưu bộ đếm và nhật ký
    with db.engine.begin() as c:
        result = _login(c, username, password, meta)
    if isinstance(result, AppError):
        raise result
    return result


def refresh(conn, token: str, meta: dict) -> dict:
    """Xoay vòng refresh token: token cũ bị thu hồi, cấp cặp token mới."""
    row = conn.execute(text(
        "SELECT rt.refresh_token_id, u.* FROM refresh_tokens rt JOIN users u USING (user_id) "
        "WHERE rt.token_hash = :h AND NOT rt.revoked AND rt.expires_at > now() AND u.status = 'ACTIVE' "
        "FOR UPDATE OF rt"), {"h": hash_token(token)}).mappings().first()
    if row is None:
        raise AppError.unauthorized("Refresh token không hợp lệ hoặc đã hết hạn")
    conn.execute(text("UPDATE refresh_tokens SET revoked = TRUE, revoked_at = now() WHERE refresh_token_id = :id"),
                 {"id": row["refresh_token_id"]})
    return _issue_tokens(conn, row, meta)


def logout(conn, token: str | None, user_id, meta: dict) -> None:
    if token:
        conn.execute(text("UPDATE refresh_tokens SET revoked = TRUE, revoked_at = now() "
                          "WHERE token_hash = :h AND user_id = :u AND NOT revoked"),
                     {"h": hash_token(token), "u": user_id})
    audit.write(conn, "LOGOUT", user_id=user_id, ip=meta.get("ip"))


def me(conn, user_id) -> dict:
    row = conn.execute(text("SELECT user_id, username, full_name, email, phone, unit_id, status, last_login_at "
                            "FROM users WHERE user_id = :u"), {"u": user_id}).mappings().first()
    if row is None:
        raise AppError.not_found()
    roles, perms = roles_and_permissions(conn, user_id)
    return {**dict(row), "roles": roles, "permissions": perms}


def change_password(conn, user_id, old: str, new: str, meta: dict) -> None:
    """Đổi mật khẩu; thu hồi mọi refresh token để các phiên khác phải đăng nhập lại."""
    hashed = conn.execute(text("SELECT password_hash FROM users WHERE user_id = :u FOR UPDATE"),
                          {"u": user_id}).scalar()
    if hashed is None:
        raise AppError.not_found()
    if not verify_password(old, hashed):
        raise AppError.bad_request("Mật khẩu hiện tại không đúng", [{"field": "old_password", "message": "không đúng"}])
    if old == new:
        raise AppError.bad_request("Mật khẩu mới phải khác mật khẩu cũ", [{"field": "new_password", "message": "trùng mật khẩu cũ"}])
    conn.execute(text("UPDATE users SET password_hash = :h WHERE user_id = :u"), {"h": hash_password(new), "u": user_id})
    conn.execute(text("UPDATE refresh_tokens SET revoked = TRUE, revoked_at = now() WHERE user_id = :u AND NOT revoked"),
                 {"u": user_id})
    audit.write(conn, "PASSWORD_CHANGE", user_id=user_id, ip=meta.get("ip"))
