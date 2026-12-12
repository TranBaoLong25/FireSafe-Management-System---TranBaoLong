from sqlalchemy import JSON, Column, DateTime, Integer, String, func

from app.database import Base


class AuditLog(Base):
    """Nhật ký thay đổi: ai làm gì với bản ghi nào, lúc nào. Chỉ thêm, không sửa/xóa."""
    __tablename__ = 'audit_logs'

    audit_log_id = Column(Integer, primary_key=True, autoincrement=True)

    # Tên đối tượng: facility, dossier, document, document_version, ...
    entity_type = Column(String(50), nullable=False, index=True)
    entity_id = Column(Integer, nullable=False, index=True)
    # Cơ sở liên quan (để xem lịch sử theo cơ sở và lọc theo quyền)
    facility_id = Column(Integer, nullable=True, index=True)

    # CREATE, UPDATE, DELETE, RESTORE, UPLOAD
    action = Column(String(20), nullable=False)
    # tham chiếu pccc-service-auth, chỉ lưu ID
    actor_id = Column(Integer, nullable=True, index=True)

    # UPDATE: {"trường": [giá trị cũ, giá trị mới]}; CREATE/DELETE: ảnh chụp các trường
    changes = Column(JSON, nullable=True)

    created_at = Column(DateTime, server_default=func.now(), nullable=False, index=True)
