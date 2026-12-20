from fastapi import APIRouter, Depends, Request, Response

from app.core.database import db
from app.core.deps import auth
from app.schemas.auth import ChangePasswordIn, LoginIn, LogoutIn, RefreshIn
from app.services import auth as svc

router = APIRouter(prefix="/auth", tags=["UC01 đăng nhập"])


def meta(request: Request) -> dict:
    return {"ip": request.client.host if request.client else None, "device": request.headers.get("user-agent")}


@router.post("/login", summary="Đăng nhập: trả access token và refresh token")
def login(body: LoginIn, request: Request):
    return {"data": svc.login(body.username, body.password, meta(request))}


@router.post("/refresh", summary="Đổi refresh token lấy cặp token mới (token cũ bị thu hồi)")
def refresh(body: RefreshIn, request: Request, c=Depends(db.conn)):
    return {"data": svc.refresh(c, body.refresh_token, meta(request))}


@router.post("/logout", status_code=204, summary="Đăng xuất: thu hồi refresh token")
def logout(body: LogoutIn, request: Request, c=Depends(db.conn), u=Depends(auth.user)):
    svc.logout(c, body.refresh_token, u.id, meta(request))
    return Response(status_code=204)


@router.get("/me", summary="Thông tin người đang đăng nhập, vai trò và quyền")
def me(c=Depends(db.conn), u=Depends(auth.user)):
    return {"data": svc.me(c, u.id)}


@router.post("/change-password", status_code=204, summary="Đổi mật khẩu của chính mình (mọi phiên phải đăng nhập lại)")
def change_password(body: ChangePasswordIn, request: Request, c=Depends(db.conn), u=Depends(auth.user)):
    svc.change_password(c, u.id, body.old_password, body.new_password, meta(request))
    return Response(status_code=204)
