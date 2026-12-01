from fastapi import APIRouter, Depends, Request

from config import settings
from proxy import forward
from security import require_user

router = APIRouter(prefix="/api/subjects", tags=["Learning - Subjects"])
BASE = settings.learning_service_url


@router.get("", summary="Danh sách môn học")
async def list_subjects(request: Request, user_id: int = Depends(require_user)):
    return await forward(request, BASE, "/subjects", user_id)


@router.post("", summary="Thêm môn học")
async def create_subject(request: Request, user_id: int = Depends(require_user)):
    return await forward(request, BASE, "/subjects", user_id)


@router.get("/{subject_id}", summary="Chi tiết môn học")
async def get_subject(subject_id: int, request: Request, user_id: int = Depends(require_user)):
    return await forward(request, BASE, f"/subjects/{subject_id}", user_id)


@router.put("/{subject_id}", summary="Sửa môn học")
async def update_subject(subject_id: int, request: Request, user_id: int = Depends(require_user)):
    return await forward(request, BASE, f"/subjects/{subject_id}", user_id)


@router.delete("/{subject_id}", summary="Xóa môn học")
async def delete_subject(subject_id: int, request: Request, user_id: int = Depends(require_user)):
    return await forward(request, BASE, f"/subjects/{subject_id}", user_id)
