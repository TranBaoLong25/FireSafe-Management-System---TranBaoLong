import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError
from starlette.exceptions import HTTPException as StarletteHTTPException

log = logging.getLogger("firesafe")


class AppError(Exception):
    """Lỗi nghiệp vụ: trả về {"error": {"code", "message", "details"}} với mã HTTP tương ứng."""

    def __init__(self, status: int, code: str, message: str, details=None):
        super().__init__(message)
        self.status, self.code, self.message, self.details = status, code, message, details

    @classmethod
    def bad_request(cls, message="Dữ liệu không hợp lệ", details=None):
        return cls(400, "VALIDATION_ERROR", message, details)

    @classmethod
    def unauthorized(cls, message="Chưa đăng nhập"):
        return cls(401, "UNAUTHORIZED", message)

    @classmethod
    def forbidden(cls, message="Không có quyền thực hiện"):
        return cls(403, "FORBIDDEN", message)

    @classmethod
    def not_found(cls, message="Không tìm thấy dữ liệu"):
        return cls(404, "NOT_FOUND", message)

    @classmethod
    def conflict(cls, message="Dữ liệu bị trùng hoặc xung đột", code="CONFLICT"):
        return cls(409, code, message)


def error_response(status: int, code: str, message: str, details=None) -> JSONResponse:
    body = {"code": code, "message": message}
    if details is not None:
        body["details"] = details
    return JSONResponse({"error": body}, status_code=status)


# Mã lỗi PostgreSQL -> lỗi HTTP (https://www.postgresql.org/docs/current/errcodes-appendix.html)
_PG = {
    "23505": AppError.conflict("Dữ liệu bị trùng (vi phạm UNIQUE)"),
    "23503": AppError.conflict("Dữ liệu liên quan không tồn tại hoặc đang được sử dụng", "REFERENCE_ERROR"),
    "23502": AppError.bad_request("Thiếu dữ liệu bắt buộc"),
    "23514": AppError.bad_request("Giá trị không nằm trong phạm vi cho phép"),
    "22P02": AppError.bad_request("Sai định dạng dữ liệu"),
    "22007": AppError.bad_request("Sai định dạng ngày giờ"),
    "22008": AppError.bad_request("Ngày giờ không hợp lệ"),
    "22003": AppError.bad_request("Số vượt quá giới hạn"),
    "22001": AppError.bad_request("Chuỗi quá dài"),
}
_SQLITE = [("UNIQUE", "23505"), ("FOREIGN KEY", "23503"), ("NOT NULL", "23502"), ("CHECK", "23514")]


def db_error(e: DBAPIError) -> AppError | None:
    state = getattr(e.orig, "sqlstate", None)  # psycopg 3
    if state is None:  # SQLite (dùng trong test của gói chung)
        msg = str(e.orig)
        state = next((s for key, s in _SQLITE if key in msg), None)
    return _PG.get(state)


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app(_: Request, e: AppError):
        return error_response(e.status, e.code, e.message, e.details)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, e: RequestValidationError):
        details = [{"field": ".".join(str(p) for p in err["loc"][1:]) or str(err["loc"][0]), "message": err["msg"]}
                   for err in e.errors()]
        return error_response(400, "VALIDATION_ERROR", "Dữ liệu không hợp lệ", details)

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, e: StarletteHTTPException):
        codes = {404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}
        return error_response(e.status_code, codes.get(e.status_code, "HTTP_ERROR"), str(e.detail))

    @app.exception_handler(DBAPIError)
    async def _db(_: Request, e: DBAPIError):
        err = db_error(e)
        if err:
            return error_response(err.status, err.code, err.message)
        log.exception("Lỗi CSDL")
        return error_response(500, "INTERNAL_ERROR", "Lỗi hệ thống")

    @app.exception_handler(Exception)
    async def _any(_: Request, e: Exception):
        log.exception("Lỗi không xử lý được")
        return error_response(500, "INTERNAL_ERROR", "Lỗi hệ thống")
