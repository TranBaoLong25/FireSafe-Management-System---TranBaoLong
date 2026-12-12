"""Lỗi nghiệp vụ và bộ xử lý lỗi toàn cục (định dạng { "error": {...} })."""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

log = logging.getLogger(__name__)


class ServiceError(Exception):
    status = 400
    code = "ERROR"

    def __init__(self, message, details=None):
        super().__init__(message)
        self.message = message
        self.details = details or {}

    def to_dict(self):
        body = {"code": self.code, "message": self.message}
        if self.details:
            body["details"] = self.details
        return {"error": body}


class ValidationError(ServiceError):
    status = 400
    code = "VALIDATION_ERROR"


class UnauthorizedError(ServiceError):
    status = 401
    code = "UNAUTHORIZED"


class ForbiddenError(ServiceError):
    status = 403
    code = "FORBIDDEN"


class NotFoundError(ServiceError):
    status = 404
    code = "NOT_FOUND"


class ConflictError(ServiceError):
    status = 409
    code = "CONFLICT"


class InvalidTransitionError(ConflictError):
    """Đi sai thứ tự trạng thái (vd duyệt kế hoạch chưa được trình)."""
    code = "INVALID_TRANSITION"


class LockedError(ConflictError):
    """Phiếu đã gửi nên bị khóa, không được sửa/xóa."""
    code = "INSPECTION_LOCKED"


_HTTP_CODES = {404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}


def _pydantic_message(err):
    if err["type"] == "missing":
        return "Bắt buộc"
    if err["type"] == "extra_forbidden":
        return "Trường không tồn tại hoặc không được phép ghi"
    return err["msg"]


def register_error_handlers(app: FastAPI):
    @app.exception_handler(ServiceError)
    async def service_error(request: Request, exc: ServiceError):
        return JSONResponse(status_code=exc.status, content=exc.to_dict())

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        details = {}
        for err in exc.errors():
            loc = [str(x) for x in err["loc"] if x not in ("body", "query", "path")]
            details.setdefault(loc[0] if loc else "body", _pydantic_message(err))
        return JSONResponse(
            status_code=400,
            content=ValidationError("Dữ liệu không hợp lệ", details).to_dict(),
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException):
        code = _HTTP_CODES.get(exc.status_code, "HTTP_ERROR")
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": code, "message": str(exc.detail)}},
        )

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception):
        log.exception("Lỗi không mong đợi")
        return JSONResponse(
            status_code=500,
            content={"error": {"code": "INTERNAL_ERROR", "message": "Lỗi hệ thống"}},
        )
