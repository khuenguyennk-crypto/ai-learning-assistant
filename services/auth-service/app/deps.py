"""Lấy user hiện tại từ header X-User-Id do API Gateway gắn vào sau khi xác thực JWT."""

from fastapi import Header, HTTPException


def current_user_id(x_user_id: int | None = Header(default=None)) -> int:
    if x_user_id is None:
        raise HTTPException(status_code=401, detail="Thiếu thông tin người dùng (X-User-Id).")
    return x_user_id
