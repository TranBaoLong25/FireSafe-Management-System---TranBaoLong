"""Service nền: CRUD chung cho mọi model.

Kiểu dữ liệu, enum, trường bắt buộc và trường lạ đã do schema Pydantic kiểm tra.
Service lo phần còn lại: khóa ngoại có tồn tại không, quy tắc nghiệp vụ (`validate`),
phân trang/lọc/tìm/sắp xếp, và chuyển lỗi CSDL thành ConflictError.
Service trả về dict; lỗi ném ra ServiceError để lớp router chuyển thành HTTP.
"""
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import ConflictError, NotFoundError, ValidationError


def to_dict(obj):
    """Chuyển một bản ghi thành dict (chỉ các cột)."""
    return {c.name: getattr(obj, c.name) for c in obj.__table__.columns}


class BaseService:
    model = None

    filter_fields = ()      # lọc bằng: ?field=value
    range_fields = ()       # lọc khoảng: ?field_from=&field_to=
    search_fields = ()      # tìm gần đúng: ?q=
    detail_relations = ()   # quan hệ kèm theo khi xem chi tiết
    default_sort = None     # vd ["template_id", "order_no"]; mặc định: PK giảm dần

    # ------------------------------------------------------ metadata
    @classmethod
    def _columns(cls):
        return {c.name: c for c in cls.model.__table__.columns}

    @classmethod
    def _pk_name(cls):
        return list(cls.model.__table__.primary_key.columns)[0].name

    # ------------------------------------------------------- truy vấn
    @classmethod
    def _base_query(cls, db: Session, filters: dict):
        return db.query(cls.model)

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
    def _get_or_404(cls, db: Session, pk: int):
        obj = db.get(cls.model, pk)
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

    @classmethod
    def _check_foreign_keys(cls, db: Session, values: dict):
        """Khóa ngoại phải trỏ tới bản ghi có thật."""
        cols = cls._columns()
        errors = {}
        for key, value in values.items():
            if value is None or key not in cols:
                continue
            for fk in cols[key].foreign_keys:
                ref = fk.column
                if db.query(ref).filter(ref == value).first() is None:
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
        """Hook chạy trước khi xóa. Ném ServiceError để chặn xóa."""

    @staticmethod
    def ensure_no_related(obj, relation: str, label: str):
        """Chặn xóa khi còn bản ghi con tham chiếu tới (ném ConflictError)."""
        if getattr(obj, relation):
            raise ConflictError(f"Không thể xóa: đang có {label} sử dụng")

    # ------------------------------------------------------------ CRUD
    @classmethod
    def get_list(cls, db: Session, *, page=1, limit=20, q=None, sort=None, filters=None):
        filters = filters or {}
        query = cls._base_query(db, filters)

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
    def get_by_id(cls, db: Session, pk: int):
        obj = cls._get_or_404(db, pk)
        result = to_dict(obj)
        for rel in cls.detail_relations:
            value = getattr(obj, rel)
            if value is None:
                result[rel] = None
            elif isinstance(value, list):
                result[rel] = [to_dict(v) for v in value]
            else:
                result[rel] = to_dict(value)
        return result

    @classmethod
    def create(cls, db: Session, data: dict):
        cls._check_foreign_keys(db, data)
        cls.validate(db, dict(data), None)
        obj = cls.model(**data)
        cls.before_save(db, obj, True)
        db.add(obj)
        cls._commit(db)
        return to_dict(obj)

    @classmethod
    def update(cls, db: Session, pk: int, data: dict):
        obj = cls._get_or_404(db, pk)
        cols = cls._columns()

        errors = {
            k: "Không được để trống"
            for k, v in data.items()
            if v is None and not cols[k].nullable
        }
        if errors:
            raise ValidationError("Dữ liệu không hợp lệ", errors)

        if data:
            cls._check_foreign_keys(db, data)
            merged = {name: getattr(obj, name) for name in cols}
            merged.update(data)
            cls.validate(db, merged, obj)
            for key, value in data.items():
                setattr(obj, key, value)
            cls.before_save(db, obj, False)
            cls._commit(db)
        return to_dict(obj)

    @classmethod
    def delete(cls, db: Session, pk: int):
        obj = cls._get_or_404(db, pk)
        cls.before_delete(db, obj)
        db.delete(obj)  # qua ORM để cascade hoạt động
        cls._commit(db)
        return {"id": pk}
