from fastapi import APIRouter, Depends, Request

from app.core.database import db
from app.core.deps import auth
from app.schemas.config import SystemConfig
from app.services import config as svc

router = APIRouter(prefix="/system-config", tags=["UC01.08 cấu hình hệ thống"])


@router.get("", summary="Xem cấu hình (ai đăng nhập cũng đọc được: giao diện cần thời gian tự đăng xuất)")
def get(c=Depends(db.conn), _=Depends(auth.user)):
    return {"data": svc.get(c)}


@router.put("", summary="Sửa cấu hình, có hiệu lực ngay và ghi nhật ký")
def update(body: SystemConfig, request: Request, c=Depends(db.conn), u=Depends(auth.require("system_config:write"))):
    return {"data": svc.update(c, body, u, request.client.host if request.client else None)}
