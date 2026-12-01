import json
import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import clients
from ..config import settings
from ..database import SessionLocal, get_db
from ..llm import stream_answer
from ..llm.client import friendly_error
from ..models import Conversation, Message
from ..deps import current_user_id
from ..schemas import AskRequest, AskResponse, ConversationOut, MessageOut
from ..services import conversations as svc

logger = logging.getLogger(__name__)

router = APIRouter(tags=["AI Assistant"])


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False, default=str)}\n\n"


def _prepare(db: Session, body: AskRequest, user_id: int):
    """Kiểm tra quyền, lấy/tạo hội thoại, lưu câu hỏi. Trả về (conv, subject, model, user_msg, history)."""
    model = body.model or settings.default_chat_model
    if model not in settings.models:
        raise HTTPException(status_code=400, detail=f"Model không được hỗ trợ. Chọn một trong: {', '.join(settings.models)}")

    if body.conversation_id is not None:
        conv = svc.get_owned_conversation(db, body.conversation_id, user_id)
        subject = clients.get_subject(conv.subject_id, user_id)
    else:
        subject = clients.get_subject(body.subject_id, user_id)
        conv = Conversation(user_id=user_id, subject_id=subject["id"])
        db.add(conv)
        db.commit()
        db.refresh(conv)

    user_msg = svc.save_user_message(db, conv, body.content)
    history = svc.load_history(db, conv, user_msg.id)
    return conv, subject, model, user_msg, history


@router.post("/chat/ask", response_model=AskResponse, status_code=201,
             summary="Hỏi đáp (trả về trọn câu trả lời, không streaming)")
def ask(body: AskRequest, user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    conv, subject, model, user_msg, history = _prepare(db, body, user_id)
    parts, sources = [], []
    try:
        for kind, payload in stream_answer(subject, user_id, body.content, history, model):
            if kind == "token":
                parts.append(payload)
            else:
                sources = payload
    except Exception as exc:  # noqa: BLE001
        logger.exception("Lỗi khi tạo câu trả lời")
        raise HTTPException(status_code=502, detail=friendly_error(exc))
    bot_msg = svc.save_bot_message(db, conv, "".join(parts), sources)
    return AskResponse(
        conversation=ConversationOut.model_validate(conv),
        user_message=MessageOut.model_validate(user_msg),
        bot_message=MessageOut.model_validate(bot_msg),
    )


@router.post("/chat/stream", summary="Hỏi đáp dạng streaming (Server-Sent Events)",
             description="Các sự kiện: `meta` (hội thoại + tin nhắn user) -> `token` (nhiều lần) -> `done` (tin nhắn bot kèm nguồn) "
                         "hoặc `error`.")
def stream_message(body: AskRequest, user_id: int = Depends(current_user_id)):
    # Dùng session riêng (không dùng Depends) vì generator còn chạy sau khi hàm này trả về
    with SessionLocal() as db:
        conv, subject, model, user_msg, history = _prepare(db, body, user_id)
        conv_data = ConversationOut.model_validate(conv).model_dump(mode="json")
        user_data = MessageOut.model_validate(user_msg).model_dump(mode="json")
        conv_id = conv.id

    def event_stream():
        yield _sse("meta", {"conversation": conv_data, "user_message": user_data})
        parts, sources = [], []
        try:
            for kind, payload in stream_answer(subject, user_id, body.content, history, model):
                if kind == "token":
                    parts.append(payload)
                    yield _sse("token", {"text": payload})
                else:
                    sources = payload
        except GeneratorExit:  # người dùng đóng trang / bấm dừng giữa chừng -> lưu phần đã có
            if parts:
                with SessionLocal() as db:
                    svc.save_bot_message(db, db.get(Conversation, conv_id), "".join(parts), [])
            raise
        except Exception as exc:  # noqa: BLE001
            logger.exception("Lỗi khi tạo câu trả lời")
            yield _sse("error", {"detail": friendly_error(exc)})
            return

        with SessionLocal() as db:
            conv_row = db.get(Conversation, conv_id)
            bot_msg = svc.save_bot_message(db, conv_row, "".join(parts), sources)
            yield _sse("done", {
                "conversation": ConversationOut.model_validate(conv_row).model_dump(mode="json"),
                "bot_message": MessageOut.model_validate(bot_msg).model_dump(mode="json"),
            })

    return StreamingResponse(event_stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@router.get("/chat/conversations", response_model=list[ConversationOut], summary="Lịch sử chat của tôi")
def list_conversations(
    subject_id: int | None = Query(default=None),
    user_id: int = Depends(current_user_id),
    db: Session = Depends(get_db),
):
    stmt = select(Conversation).where(Conversation.user_id == user_id).order_by(Conversation.updated_at.desc())
    if subject_id is not None:
        stmt = stmt.where(Conversation.subject_id == subject_id)
    return db.scalars(stmt).all()


@router.get("/chat/conversations/{conversation_id}/messages", response_model=list[MessageOut],
            summary="Toàn bộ tin nhắn của một hội thoại")
def list_messages(conversation_id: int, user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    conv = svc.get_owned_conversation(db, conversation_id, user_id)
    return db.scalars(select(Message).where(Message.conversation_id == conv.id).order_by(Message.id)).all()


@router.delete("/chat/conversations/{conversation_id}", status_code=204, summary="Xóa một hội thoại")
def delete_conversation(conversation_id: int, user_id: int = Depends(current_user_id), db: Session = Depends(get_db)):
    conv = svc.get_owned_conversation(db, conversation_id, user_id)
    db.delete(conv)
    db.commit()


# ---- API nội bộ: learning-service gọi khi xóa môn học ----
@router.delete("/internal/subjects/{subject_id}/conversations", status_code=204, tags=["Internal"],
               summary="[Nội bộ] Xóa toàn bộ lịch sử chat của một môn học")
def internal_delete_subject_conversations(subject_id: int, owner_id: int = Query(...), db: Session = Depends(get_db)):
    convs = db.scalars(select(Conversation).where(Conversation.subject_id == subject_id,
                                                  Conversation.user_id == owner_id)).all()
    for conv in convs:
        db.delete(conv)
    db.commit()
