"""Service nền: CRUD chung cho mọi model.

Kiểu dữ liệu, enum, trường bắt buộc và trường lạ đã do schema Pydantic kiểm tra.
Service lo phần còn lại: khóa ngoại có tồn tại không, quy tắc nghiệp vụ (`validate`),
phân trang/lọc/tìm/sắp xếp, chuyển lỗi CSDL thành ConflictError, và ba việc dùng chung:

- Phạm vi xem dữ liệu (`access_conditions`): ẩn bản ghi đã xóa mềm, giới hạn theo chủ cơ sở.
- Xóa mềm (`soft_delete = True`): đánh dấu deleted_at thay vì xóa dòng; có `restore`.
- Nhật ký thay đổi (`audit_entity`): ghi AuditLog cùng transaction với thay đổi.

Service trả về dict; lỗi ném ra ServiceError để lớp router chuyển thành HTTP.
"""
from datetime import date, datetime, timezone

from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import ConflictError, NotFoundError, ValidationError
from app.models import AuditLog

# Cột không đưa vào ảnh chụp của nhật ký (do hệ thống sinh hoặc nội bộ)
_SNAPSHOT_SKIP = {"created_at", "updated_at", "uploaded_at", "deleted_at", "deleted_by", "storage_key"}


def to_dict(obj):
    """Chuyển một bản ghi thành dict (chỉ các cột)."""
    return {c.name: getattr(obj, c.name) for c in obj.__table__.columns}


def jsonable(value):
    return value.isoformat() if isinstance(value, (date, datetime)) else value


def snapshot(obj):
    """Ảnh chụp các trường có giá trị của bản ghi, để ghi vào nhật ký."""
    out = {}
    for c in obj.__table__.columns:
        value = getattr(obj, c.name)
        if c.name not in _SNAPSHOT_SKIP and value is not None:
            out[c.name] = jsonable(value)
    return out


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class BaseService:
    model = None

    filter_fields = ()      # lọc bằng: ?field=value
    range_fields = ()       # lọc khoảng: ?field_from=&field_to=
    search_fields = ()      # tìm gần đúng: ?q=
    detail_relations = ()   # quan hệ kèm theo khi xem chi tiết
    default_sort = None     # vd ["template_id", "order_no"]; mặc định: PK giảm dần

    soft_delete = False     # True: xóa mềm (model phải có SoftDeleteMixin)
    audit_entity = None     # tên đối tượng trong nhật ký; None = không ghi nhật ký
    # Cột khóa ngoại -> hàm kiểm tra người gọi có truy cập được bản ghi cha không
    parent_checks = {}

    # ------------------------------------------------------ metadata
    @classmethod
    def _columns(cls):
        return {c.name: c for c in cls.model.__table__.columns}

    @classmethod
    def _pk_name(cls):
        return list(cls.model.__table__.primary_key.columns)[0].name

    # ----------------------------------------------------- phạm vi xem
    @classmethod
    def access_conditions(cls, actor, trash=False):
        """Điều kiện SQL giới hạn bản ghi người gọi được thấy. Mặc định: không giới hạn.
        `trash=True`: chỉ bản ghi đã xóa mềm (thùng rác)."""
        return []

    @classmethod
    def facility_id_of(cls, db: Session, obj):
        """Cơ sở liên quan tới bản ghi (ghi vào nhật ký). Mặc định: không có."""
        return None

    # ------------------------------------------------------- truy vấn
    @classmethod
    def _base_query(cls, db: Session, filters: dict, actor=None, trash=False):
        return db.query(cls.model).filter(*cls.access_conditions(actor, trash))

    @classmethod
    def _order_by(cls, sort):
        cols = cls._columns()
        spec = sort.split(",") if sort else (cls.default_sort or ["-" + cls._pk_name()])
        order = []
        for item in spec:
            item = item.strip()
            if not item:
                continue
            name = item.lstrip("-")
            if name not in cols:
                raise ValidationError("Dữ liệu không hợp lệ", {"sort": f"Cột '{name}' không tồn tại"})
            col = getattr(cls.model, name)
            order.append(col.desc() if item.startswith("-") else col.asc())
        return order

    @classmethod
    def _get_visible(cls, db: Session, pk: int, actor=None, trash=False):
        """Lấy bản ghi mà người gọi được thấy; không có (hoặc bị ẩn) thì 404."""
        obj = (
            db.query(cls.model)
            .filter(getattr(cls.model, cls._pk_name()) == pk,
                    *cls.access_conditions(actor, trash))
            .first()
        )
        if obj is None:
            raise NotFoundError(f"Không tìm thấy {cls.model.__name__} id={pk}")
        return obj

    @staticmethod
    def _commit(db: Session):
        try:
            db.commit()
        except IntegrityError as e:
            db.rollback()
            reason = str(e.orig).splitlines()[0] if e.orig else "Vi phạm ràng buộc"
            raise ConflictError("Dữ liệu trùng hoặc vi phạm ràng buộc", {"reason": reason})

    @staticmethod
    def _flush(db: Session):
        try:
            db.flush()
        except IntegrityError as e:
            db.rollback()
            reason = str(e.orig).splitlines()[0] if e.orig else "Vi phạm ràng buộc"
            raise ConflictError("Dữ liệu trùng hoặc vi phạm ràng buộc", {"reason": reason})

    @classmethod
    def _check_foreign_keys(cls, db: Session, values: dict, actor=None):
        """Khóa ngoại phải trỏ tới bản ghi có thật, và (với bản ghi cha) người gọi phải
        truy cập được bản ghi đó. Cha đã xóa mềm hay ngoài phạm vi báo như không tồn tại."""
        cols = cls._columns()
        errors = {}
        for key, value in values.items():
            if value is None or key not in cols:
                continue
            for fk in cols[key].foreign_keys:
                ref = fk.column
                if db.query(ref).filter(ref == value).first() is None:
                    errors[key] = "Bản ghi tham chiếu không tồn tại"
            check = cls.parent_checks.get(key)
            if check is not None and key not in errors and not check(db, value, actor):
                errors[key] = "Bản ghi tham chiếu không tồn tại"
        if errors:
            raise ValidationError("Dữ liệu không hợp lệ", errors)

    # ----------------------------------------------------------- hook
    @classmethod
    def validate(cls, db: Session, merged: dict, instance=None):
        """Hook kiểm tra nghiệp vụ. `merged` = giá trị hiện có + giá trị gửi lên.
        Ném ValidationError/LockedError nếu sai. `instance` là None khi tạo mới."""

    @classmethod
    def before_save(cls, db: Session, obj, is_new: bool):
        """Hook chạy sau validate, ngay trước khi lưu (gán giá trị liên quan...).
        Khi tạo mới, `obj` CHƯA được thêm vào session."""

    @classmethod
    def before_delete(cls, db: Session, obj):
        """Hook chạy trước khi xóa (cả xóa mềm). Ném ServiceError để chặn xóa."""

    @staticmethod
    def ensure_no_related(obj, relation: str, label: str):
        """Chặn xóa khi còn bản ghi con tham chiếu tới (ném ConflictError)."""
        if getattr(obj, relation):
            raise ConflictError(f"Không thể xóa: đang có {label} sử dụng")

    # ------------------------------------------------------- nhật ký
    @classmethod
    def _audit(cls, db: Session, entity_id, facility_id, action, changes, actor):
        if cls.audit_entity is None:
            return
        db.add(AuditLog(
            entity_type=cls.audit_entity, entity_id=entity_id, facility_id=facility_id,
            action=action, actor_id=actor.user_id if actor else None,
            changes=changes or None,
        ))

    # ------------------------------------------------------------ CRUD
    @classmethod
    def get_list(cls, db: Session, *, page=1, limit=20, q=None, sort=None, filters=None,
                 actor=None, trash=False):
        filters = filters or {}
        query = cls._base_query(db, filters, actor, trash)

        for f in cls.filter_fields:
            if filters.get(f) is not None:
                query = query.filter(getattr(cls.model, f) == filters[f])

        for f in cls.range_fields:
            if filters.get(f + "_from") is not None:
                query = query.filter(getattr(cls.model, f) >= filters[f + "_from"])
            if filters.get(f + "_to") is not None:
                query = query.filter(getattr(cls.model, f) <= filters[f + "_to"])

        q = (q or "").strip()
        if q and cls.search_fields:
            escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            like = f"%{escaped}%"
            query = query.filter(
                or_(*[getattr(cls.model, f).ilike(like, escape="\\") for f in cls.search_fields])
            )

        total = query.count()
        rows = (
            query.order_by(*cls._order_by(sort))
            .offset((page - 1) * limit)
            .limit(limit)
            .all()
        )
        return {
            "data": [to_dict(r) for r in rows],
            "meta": {
                "page": page,
                "limit": limit,
                "total": total,
                "total_pages": (total + limit - 1) // limit,
            },
        }

    @classmethod
    def get_by_id(cls, db: Session, pk: int, actor=None):
        obj = cls._get_visible(db, pk, actor)
        result = to_dict(obj)
        for rel in cls.detail_relations:
            value = getattr(obj, rel)
            if value is None:
                result[rel] = None
            elif isinstance(value, list):
                # bỏ các bản ghi con đã xóa mềm
                result[rel] = [to_dict(v) for v in value if getattr(v, "deleted_at", None) is None]
            else:
                result[rel] = to_dict(value)
        return result

    @classmethod
    def create(cls, db: Session, data: dict, actor=None):
        cls._check_foreign_keys(db, data, actor)
        cls.validate(db, dict(data), None)
        obj = cls.model(**data)
        cls.before_save(db, obj, True)
        db.add(obj)
        cls._flush(db)
        cls._audit(db, getattr(obj, cls._pk_name()), cls.facility_id_of(db, obj),
                   "CREATE", snapshot(obj), actor)
        cls._commit(db)
        return to_dict(obj)

    @classmethod
    def update(cls, db: Session, pk: int, data: dict, actor=None):
        obj = cls._get_visible(db, pk, actor)
        cols = cls._columns()

        errors = {
            k: "Không được để trống"
            for k, v in data.items()
            if v is None and not cols[k].nullable
        }
        if errors:
            raise ValidationError("Dữ liệu không hợp lệ", errors)

        if data:
            cls._check_foreign_keys(db, data, actor)
            merged = {name: getattr(obj, name) for name in cols}
            merged.update(data)
            cls.validate(db, merged, obj)
            before = {key: getattr(obj, key) for key in data}
            for key, value in data.items():
                setattr(obj, key, value)
            cls.before_save(db, obj, False)
            changes = {
                key: [jsonable(before[key]), jsonable(value)]
                for key, value in data.items() if before[key] != value
            }
            cls._flush(db)
            if changes:
                cls._audit(db, pk, cls.facility_id_of(db, obj), "UPDATE", changes, actor)
            cls._commit(db)
        return to_dict(obj)

    @classmethod
    def delete(cls, db: Session, pk: int, actor=None):
        obj = cls._get_visible(db, pk, actor)
        cls.before_delete(db, obj)
        facility_id = cls.facility_id_of(db, obj)
        if cls.soft_delete:
            obj.deleted_at = utcnow()
            obj.deleted_by = actor.user_id if actor else None
            cls._flush(db)
            cls._audit(db, pk, facility_id, "DELETE", None, actor)
        else:
            removed = snapshot(obj)
            db.delete(obj)  # qua ORM để cascade hoạt động
            cls._flush(db)
            cls._audit(db, pk, facility_id, "DELETE", removed, actor)
        cls._commit(db)
        return {"id": pk}

    @classmethod
    def restore(cls, db: Session, pk: int, actor=None):
        """Khôi phục bản ghi đã xóa mềm. Cha còn bị xóa thì không thấy bản ghi -> 404
        (phải khôi phục cha trước)."""
        if not cls.soft_delete:
            raise NotFoundError("Loại dữ liệu này không hỗ trợ khôi phục")
        obj = cls._get_visible(db, pk, actor, trash=True)
        obj.deleted_at = None
        obj.deleted_by = None
        cls._flush(db)
        cls._audit(db, pk, cls.facility_id_of(db, obj), "RESTORE", None, actor)
        cls._commit(db)
        return to_dict(obj)
