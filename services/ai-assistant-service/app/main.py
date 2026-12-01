from contextlib import asynccontextmanager

from fastapi import FastAPI

from .database import init_db
from .routes import chat


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="AI Assistant Service",
    version="1.0.0",
    description="Hỏi đáp với AI dựa trên tài liệu của môn học (RAG), kèm nguồn trích dẫn; lưu và quản lý lịch sử chat.",
    lifespan=lifespan,
)
app.include_router(chat.router)


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok", "service": "ai-assistant-service"}
