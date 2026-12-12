"""Quy tắc "ai được thấy dữ liệu nào": xóa mềm theo cây cha-con và phạm vi chủ cơ sở.

Cây cha-con: Cơ sở > Hồ sơ PCCC > Tài liệu > Phiên bản. Một bản ghi chỉ hiện khi bản thân
và mọi cha của nó chưa bị xóa mềm (xóa cơ sở thì hồ sơ, tài liệu trong đó tự ẩn theo,
không phải đánh dấu từng dòng; khôi phục cơ sở thì tất cả hiện lại).

Chủ cơ sở (actor.scoped) còn bị giới hạn ở những cơ sở có liên kết FacilityOwner với
owner_user_id = id của họ và còn hiệu lực (from_date/to_date) hôm nay.
"""
from datetime import date

from sqlalchemy import false, or_, select

from app.models import Document, DocumentVersion, Facility, FacilityOwner, FireSafetyDossier


def is_scoped(actor) -> bool:
    return actor is not None and actor.scoped


def owned_facility_ids(actor):
    """Các cơ sở mà chủ cơ sở này đang sở hữu."""
    if actor.user_id is None:
        return select(FacilityOwner.facility_id).where(false())
    today = date.today()
    return select(FacilityOwner.facility_id).where(
        FacilityOwner.owner_user_id == actor.user_id,
        or_(FacilityOwner.to_date.is_(None), FacilityOwner.to_date >= today),
        or_(FacilityOwner.from_date.is_(None), FacilityOwner.from_date <= today),
    )


# ---- tập id nhìn thấy được (đã tính xóa mềm của cả cây cha và phạm vi chủ cơ sở) ----
def visible_facility_ids(actor=None):
    query = select(Facility.facility_id).where(Facility.deleted_at.is_(None))
    if is_scoped(actor):
        query = query.where(Facility.facility_id.in_(owned_facility_ids(actor)))
    return query


def visible_dossier_ids(actor=None):
    return select(FireSafetyDossier.dossier_id).where(
        FireSafetyDossier.deleted_at.is_(None),
        FireSafetyDossier.facility_id.in_(visible_facility_ids(actor)),
    )


def visible_document_ids(actor=None):
    return select(Document.document_id).where(
        Document.deleted_at.is_(None),
        Document.dossier_id.in_(visible_dossier_ids(actor)),
    )


# ---- điều kiện lọc cho từng loại model (dùng trong service.access_conditions) ----
def _own(model, trash):
    return model.deleted_at.isnot(None) if trash else model.deleted_at.is_(None)


def facility_conditions(actor, trash=False):
    conds = [_own(Facility, trash)]
    if is_scoped(actor):
        conds.append(Facility.facility_id.in_(owned_facility_ids(actor)))
    return conds


def facility_child_conditions(column, actor):
    """Bản ghi con trực tiếp của cơ sở (chủ sở hữu, người liên hệ, phương án chữa cháy)."""
    return [column.in_(visible_facility_ids(actor))]


def dossier_conditions(actor, trash=False):
    return [
        _own(FireSafetyDossier, trash),
        FireSafetyDossier.facility_id.in_(visible_facility_ids(actor)),
    ]


def document_conditions(actor, trash=False):
    return [_own(Document, trash), Document.dossier_id.in_(visible_dossier_ids(actor))]


def version_conditions(actor):
    return [DocumentVersion.document_id.in_(visible_document_ids(actor))]


# ---- kiểm tra quyền truy cập bản ghi cha khi ghi (tạo/sửa bản ghi con) ----
def can_access_facility(db, facility_id, actor) -> bool:
    return db.query(Facility.facility_id).filter(
        Facility.facility_id == facility_id,
        Facility.facility_id.in_(visible_facility_ids(actor)),
    ).first() is not None


def can_access_dossier(db, dossier_id, actor) -> bool:
    return db.query(FireSafetyDossier.dossier_id).filter(
        FireSafetyDossier.dossier_id == dossier_id,
        FireSafetyDossier.dossier_id.in_(visible_dossier_ids(actor)),
    ).first() is not None


def can_access_document(db, document_id, actor) -> bool:
    return db.query(Document.document_id).filter(
        Document.document_id == document_id,
        Document.document_id.in_(visible_document_ids(actor)),
    ).first() is not None


# ---- tìm cơ sở của một bản ghi (ghi vào nhật ký) ----
def facility_of_dossier(db, dossier_id):
    return db.query(FireSafetyDossier.facility_id).filter(
        FireSafetyDossier.dossier_id == dossier_id).scalar()


def facility_of_document(db, document_id):
    return db.query(FireSafetyDossier.facility_id).join(
        Document, Document.dossier_id == FireSafetyDossier.dossier_id
    ).filter(Document.document_id == document_id).scalar()
