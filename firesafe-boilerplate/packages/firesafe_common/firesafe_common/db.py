import warnings

from sqlalchemy import MetaData, Table, create_engine, exc


class Database:
    """Kết nối CSDL của 1 service. Bảng được định nghĩa trong db/init/*.sql,
    code chỉ đọc cấu trúc bảng từ CSDL (reflection) nên không phải khai báo lại."""

    def __init__(self, url: str, **engine_kw):
        self.engine = create_engine(url, pool_pre_ping=True, **engine_kw)
        self.metadata = MetaData()

    def table(self, name: str) -> Table:
        if name not in self.metadata.tables:
            with warnings.catch_warnings():  # kiểu PostGIS (geometry) SQLAlchemy không biết: vẫn đọc được
                warnings.simplefilter("ignore", exc.SAWarning)
                Table(name, self.metadata, autoload_with=self.engine)
        return self.metadata.tables[name]

    def forget_tables(self):
        """Gọi sau khi tạo lại CSDL (test) để đọc lại cấu trúc bảng."""
        self.metadata.clear()

    def conn(self):
        """Dependency FastAPI: mỗi request 1 transaction, lỗi thì rollback toàn bộ."""
        with self.engine.begin() as c:
            yield c
