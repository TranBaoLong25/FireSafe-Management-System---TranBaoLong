-- ============================================================
-- Tuần 9: phân quyền đúng người (T9-04), cấu hình hệ thống (T9-06).
-- CSDL mới: Docker tự chạy. CSDL đang có dữ liệu: chạy tay 1 lần (chạy lại cũng không sao), lệnh ở README.
-- ============================================================

-- T9-04: đổi tình trạng thiết bị; sửa cấu hình hệ thống
INSERT INTO permissions (code, name, module, action) VALUES
  ('equipment:update_status', 'Đổi tình trạng thiết bị (UC04)', 'equipment', 'update_status'),
  ('system_config:write', 'Sửa cấu hình hệ thống (UC01.08)', 'system_config', 'write')
ON CONFLICT (code) DO NOTHING;

INSERT INTO role_permissions (role_id, permission_id)
SELECT r.role_id, p.permission_id FROM roles r JOIN permissions p
  ON (r.code = 'ADMIN' AND p.code IN ('equipment:update_status', 'system_config:write'))
  OR (r.code = 'INSPECTOR' AND p.code = 'equipment:update_status')
ON CONFLICT DO NOTHING;

-- T9-04: lãnh đạo và người xem không xem danh sách người dùng, nhật ký hệ thống
DELETE FROM role_permissions rp USING roles r, permissions p
WHERE rp.role_id = r.role_id AND rp.permission_id = p.permission_id
  AND r.code IN ('MANAGER', 'VIEWER') AND p.code IN ('user:read', 'audit:read');

-- T9-04: mã đơn vị là UUID nhưng mã cơ sở (service facility) là số, nên phạm vi lưu dạng chữ
DROP INDEX IF EXISTS uq_user_roles;
ALTER TABLE user_roles ALTER COLUMN scope_id TYPE VARCHAR(50) USING scope_id::text;
CREATE UNIQUE INDEX uq_user_roles ON user_roles(user_id, role_id, COALESCE(scope_type, ''), COALESCE(scope_id, ''));

-- T9-06: cấu hình hệ thống, luôn có đúng 1 dòng
CREATE TABLE IF NOT EXISTS system_config (
  id                 BOOLEAN PRIMARY KEY DEFAULT TRUE CHECK (id),
  max_failed_logins  INTEGER NOT NULL DEFAULT 5  CHECK (max_failed_logins BETWEEN 3 AND 20),
  lock_minutes       INTEGER NOT NULL DEFAULT 15 CHECK (lock_minutes BETWEEN 1 AND 1440),
  idle_minutes       INTEGER NOT NULL DEFAULT 30 CHECK (idle_minutes BETWEEN 1 AND 480)
);
INSERT INTO system_config DEFAULT VALUES ON CONFLICT DO NOTHING;
