from sqlalchemy import Column, Integer, Enum, ForeignKey, UniqueConstraint, Index, text
from sqlalchemy.orm import relationship

from app.database import Base


class InspectionTeamMember(Base):
    """Thành viên đoàn kiểm tra."""
    __tablename__ = 'inspection_team_members'
    __table_args__ = (
        UniqueConstraint('official_inspection_id', 'user_id', name='uq_team_member_user'),
        # Mỗi cuộc kiểm tra chỉ có một trưởng đoàn. Phải khai báo cả hai dialect:
        # thiếu sqlite_where thì SQLite tạo index duy nhất trên mọi thành viên.
        Index(
            'uq_team_one_leader',
            'official_inspection_id',
            unique=True,
            postgresql_where=text("role = 'LEADER'"),
            sqlite_where=text("role = 'LEADER'")
        ),
    )

    team_member_id = Column(Integer, primary_key=True, autoincrement=True)

    official_inspection_id = Column(
        Integer,
        ForeignKey('official_inspections.inspection_id', ondelete='CASCADE'),
        nullable=False,
        index=True
    )

    # tham chiếu pccc-service-auth
    user_id = Column(Integer, nullable=False)

    role = Column(
        Enum('LEADER', 'MEMBER', 'SECRETARY', name='inspection_team_roles'),
        nullable=False
    )

    official_inspection = relationship("OfficialInspection", back_populates="team_members")
