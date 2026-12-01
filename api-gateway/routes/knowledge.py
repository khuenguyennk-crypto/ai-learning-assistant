from fastapi import APIRouter, Depends, Request

from config import settings
from proxy import forward
from security import require_user

# Chỉ công khai 2 API an toàn; các API đánh chỉ mục/xóa vector là nội bộ (document-service gọi trực tiếp)
router = APIRouter(prefix="/api/knowledge", tags=["Knowledge Base"])
BASE = settings.knowledge_service_url


@router.get("/documents", summary="Các tài liệu trong kho tri thức (?subject_id=)")
async def list_knowledge_documents(request: Request, user_id: int = Depends(require_user)):
    return await forward(request, BASE, "/knowledge/documents", user_id)


@router.post("/search", summary="Tìm kiếm ngữ nghĩa / hybrid trong một môn học")
async def search(request: Request, user_id: int = Depends(require_user)):
    return await forward(request, BASE, "/knowledge/search", user_id)
