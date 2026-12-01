"""Lưu / đọc hội thoại trong CSDL của assistant-service."""

from datetime import datetime, timezone

from fastapi import HTTPException
from langchain_core.messages import AIMessage, HumanMessage
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..models import Conversation, Message


def make_title(text: str, limit: int = 60) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def get_owned_conversation(db: Session, conversation_id: int, user_id: int) -> Conversation:
    conv = db.scalar(select(Conversation).where(Conversation.id == conversation_id, Conversation.user_id == user_id))
    if conv is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy hội thoại.")
    return conv


def save_user_message(db: Session, conv: Conversation, content: str) -> Message:
    is_first = db.scalar(select(Message.id).where(Message.conversation_id == conv.id).limit(1)) is None
    msg = Message(conversation_id=conv.id, role="user", content=content)
    db.add(msg)
    if is_first:
        conv.title = make_title(content)
    conv.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(msg)
    return msg


def save_bot_message(db: Session, conv: Conversation, content: str, sources: list | None) -> Message:
    msg = Message(conversation_id=conv.id, role="assistant", content=content, sources=sources or None)
    db.add(msg)
    conv.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(msg)
    return msg


def load_history(db: Session, conv: Conversation, before_message_id: int) -> list:
    """Bộ nhớ hội thoại: các tin nhắn gần nhất TRƯỚC câu hỏi hiện tại (tối đa chat_memory_limit)."""
    rows = db.scalars(
        select(Message).where(Message.conversation_id == conv.id, Message.id < before_message_id)
        .order_by(Message.id.desc()).limit(settings.chat_memory_limit)
    ).all()
    return [HumanMessage(content=m.content) if m.role == "user" else AIMessage(content=m.content)
            for m in reversed(rows)]
