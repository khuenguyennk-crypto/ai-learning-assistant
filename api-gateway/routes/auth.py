from fastapi import APIRouter, Depends, Request

from config import settings
from proxy import forward
from security import require_user

router = APIRouter(prefix="/api/auth", tags=["Auth"])
BASE = settings.auth_service_url


@router.post("/register", summary="Đăng ký (email + mật khẩu)")
async def register(request: Request):
    return await forward(request, BASE, "/auth/register")


@router.post("/login", summary="Đăng nhập (email + mật khẩu)")
async def login(request: Request):
    return await forward(request, BASE, "/auth/login")


@router.post("/google", summary="Đăng nhập bằng Google OAuth")
async def google(request: Request):
    return await forward(request, BASE, "/auth/google")


@router.get("/me", summary="Thông tin người dùng đang đăng nhập")
async def me(request: Request, user_id: int = Depends(require_user)):
    return await forward(request, BASE, "/auth/me", user_id)
