"""Danh sách quyền (permission) dùng trong service. Khớp claim `permissions` của token.

Quy ước: <nhóm>:<hành động>. Nhóm `facility` gồm cơ sở và dữ liệu đi kèm (loại hình,
tổ chức, chủ sở hữu, người liên hệ); nhóm `dossier` gồm hồ sơ PCCC, tài liệu, phiên bản,
file và phương án chữa cháy.
"""
FACILITY_READ = "facility:read"
FACILITY_WRITE = "facility:write"
FACILITY_DELETE = "facility:delete"      # xóa (mềm) cơ sở
FACILITY_RESTORE = "facility:restore"    # khôi phục, xem thùng rác cơ sở

DOSSIER_READ = "dossier:read"
DOSSIER_WRITE = "dossier:write"          # gồm tải file lên
DOSSIER_DELETE = "dossier:delete"        # xóa (mềm) hồ sơ, tài liệu
DOSSIER_RESTORE = "dossier:restore"

AUDIT_READ = "audit:read"                # xem lịch sử thay đổi

ALL_PERMISSIONS = (
    FACILITY_READ, FACILITY_WRITE, FACILITY_DELETE, FACILITY_RESTORE,
    DOSSIER_READ, DOSSIER_WRITE, DOSSIER_DELETE, DOSSIER_RESTORE,
    AUDIT_READ,
)
