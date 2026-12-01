from fastapi import APIRouter, Depends, Request

from config import settings
from proxy import forward
from security import require_user

router = APIRouter(prefix="/api/chat", tags=["AI Assistant"])
BASE = settings.assistant_service_url


@router.post("/ask", summary="Hỏi đáp (không streaming)")
async def ask(request: Request, user_id: int = Depends(require_user)):
    return await forward(request, BASE, "/chat/ask", user_id)


@router.post("/stream", summary="Hỏi đáp dạng streaming (SSE)")
async def stream(request: Request, user_id: int = Depends(require_user)):
    return await forward(request, BASE, "/chat/stream", user_id)


@router.get("/conversations", summary="Lịch sử chat (?subject_id=)")
async def list_conversations(request: Request, user_id: int = Depends(require_user)):
    return await forward(request, BASE, "/chat/conversations", user_id)


@router.get("/conversations/{conversation_id}/messages", summary="Tin nhắn của một hội thoại")
async def list_messages(conversation_id: int, request: Request, user_id: int = Depends(require_user)):
    return await forward(request, BASE, f"/chat/conversations/{conversation_id}/messages", user_id)


@router.delete("/conversations/{conversation_id}", summary="Xóa một hội thoại")
async def delete_conversation(conversation_id: int, request: Request, user_id: int = Depends(require_user)):
    return await forward(request, BASE, f"/chat/conversations/{conversation_id}", user_id)
