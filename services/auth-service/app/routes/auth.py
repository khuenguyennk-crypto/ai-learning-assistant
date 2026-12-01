from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user_id
from ..models import User
from ..schemas import GoogleLoginRequest, LoginRequest, RegisterRequest, TokenOut, UserOut
from ..security import create_access_token, hash_password, verify_google_token, verify_password

router = APIRouter(prefix="/auth", tags=["Auth"])


def _token_response(user: User) -> TokenOut:
    return TokenOut(access_token=create_access_token(user.id, user.email), user=UserOut.model_validate(user))


@router.post("/register", response_model=TokenOut, status_code=201, summary="Đăng ký bằng email + mật khẩu")
def register(body: RegisterRequest, db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="Email này đã được đăng ký.")
    user = User(email=email, full_name=body.full_name.strip(), password_hash=hash_password(body.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return _token_response(user)


@router.post("/login", response_model=TokenOut, summary="Đăng nhập bằng email + mật khẩu")
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if user is None or not user.password_hash or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email hoặc mật khẩu không đúng.")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Tài khoản đã bị khóa.")
    return _token_response(user)


@router.post("/google", response_model=TokenOut, summary="Đăng nhập bằng Google OAuth")
def google_login(body: GoogleLoginRequest, db: Session = Depends(get_db)):
    try:
        info = verify_google_token(body.id_token)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    if info is None:
        raise HTTPException(status_code=401, detail="Google token không hợp lệ.")
    if not info["email_verified"]:
        raise HTTPException(status_code=401, detail="Email Google chưa được xác minh.")

    user = db.scalar(select(User).where(User.email == info["email"]))
    if user is None:
        user = User(email=info["email"], full_name=info["full_name"], avatar=info["avatar"],
                    google_id=info["google_id"])
        db.add(user)
    else:
        if user.google_id and user.google_id != info["google_id"]:
            raise HTTPException(status_code=401, detail="Tài khoản Google không khớp với người dùng này.")
        user.google_id = user.google_id or info["google_id"]
        user.full_name = user.full_name or info["full_name"]
        user.avatar = info["avatar"] or user.avatar
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Tài khoản đã bị khóa.")
    db.commit()
    db.refresh(user)
    return _token_response(user)


@router.get("/me", response_model=UserOut, summary="Thông tin người dùng đang đăng nhập")
def me(user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng.")
    return user
