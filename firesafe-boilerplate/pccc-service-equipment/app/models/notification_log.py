from sqlalchemy import Column, DateTime, Enum, Integer, String, Text, func

from app.database import Base


class NotificationLog(Base):
    """Nhật ký gửi thông báo (UC10.09): mỗi dòng là một thư gửi tới một người nhận.

    PENDING: chưa gửi hoặc lỗi và đang chờ gửi lại (xem next_attempt_at);
    SENT: đã gửi; FAILED: lỗi không gửi lại nữa (xem last_error).
    Dịch vụ dùng chung: cảnh báo, lịch kiểm tra, biên bản, quên mật khẩu (cột purpose).
    """
    __tablename__ = 'notification_logs'

    notification_id = Column(Integer, primary_key=True, autoincrement=True)

    channel = Column(String(20), nullable=False, default='EMAIL')

    purpose = Column(
        Enum('ALERT', 'INSPECTION_SCHEDULE', 'INSPECTION_MINUTES', 'PASSWORD_RESET', 'OTHER',
             name='notification_purposes'),
        nullable=False, default='OTHER', index=True
    )

    source = Column(String(100), nullable=True)      # service hoặc chức năng gọi tới
    reference = Column(String(100), nullable=True)   # mã đối tượng liên quan, vd mã biên bản

    recipient = Column(String(255), nullable=False, index=True)
    subject = Column(String(255), nullable=False)
    body = Column(Text, nullable=True)  # thư quên mật khẩu bị xóa nội dung sau khi gửi xong

    status = Column(
        Enum('PENDING', 'SENT', 'FAILED', name='notification_statuses'),
        nullable=False, default='PENDING', index=True
    )

    attempts = Column(Integer, nullable=False, default=0)
    max_attempts = Column(Integer, nullable=False, default=3)
    last_error = Column(String(500), nullable=True)
    next_attempt_at = Column(DateTime, nullable=True)
    sent_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
