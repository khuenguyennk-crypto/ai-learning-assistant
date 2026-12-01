from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import update

from .database import SessionLocal, init_db
from .models import KnowledgeDocument
from .routes import knowledge


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    # Service khởi động lại giữa chừng => các tác vụ đang chạy đã mất, đánh dấu lỗi để người dùng bấm đọc lại
    with SessionLocal() as db:
        db.execute(update(KnowledgeDocument).where(KnowledgeDocument.status == "PROCESSING").values(
            status="FAILED", progress=0, error_message="Bị gián đoạn do service khởi động lại. Hãy đọc lại tài liệu."))
        db.commit()
    yield


app = FastAPI(
    title="Knowledge Service",
    version="1.0.0",
    description="Kho tri thức: chunking, embeddings (OpenAI), vector store (FAISS) và tìm kiếm ngữ nghĩa/hybrid.",
    lifespan=lifespan,
)
app.include_router(knowledge.router)


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok", "service": "knowledge-service"}
