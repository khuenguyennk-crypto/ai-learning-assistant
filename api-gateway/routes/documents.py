from fastapi import APIRouter, Depends, Request

from config import settings
from proxy import forward
from security import require_user

router = APIRouter(prefix="/api/documents", tags=["Documents"])
BASE = settings.document_service_url


@router.get("", summary="Danh sách tài liệu (?subject_id=)")
async def list_documents(request: Request, user_id: int = Depends(require_user)):
    return await forward(request, BASE, "/documents", user_id)


@router.post("", summary="Upload tài liệu (multipart: subject_id, title, file)")
async def upload_document(request: Request, user_id: int = Depends(require_user)):
    return await forward(request, BASE, "/documents", user_id)


@router.get("/{document_id}", summary="Chi tiết / trạng thái tài liệu")
async def get_document(document_id: int, request: Request, user_id: int = Depends(require_user)):
    return await forward(request, BASE, f"/documents/{document_id}", user_id)


@router.delete("/{document_id}", summary="Xóa tài liệu")
async def delete_document(document_id: int, request: Request, user_id: int = Depends(require_user)):
    return await forward(request, BASE, f"/documents/{document_id}", user_id)


@router.get("/{document_id}/download", summary="Tải file gốc")
async def download_document(document_id: int, request: Request, user_id: int = Depends(require_user)):
    return await forward(request, BASE, f"/documents/{document_id}/download", user_id)


@router.post("/{document_id}/process", summary="Đọc tài liệu vào kho tri thức")
async def process_document(document_id: int, request: Request, user_id: int = Depends(require_user)):
    return await forward(request, BASE, f"/documents/{document_id}/process", user_id)
