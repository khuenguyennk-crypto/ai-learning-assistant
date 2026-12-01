from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import update

from .database import SessionLocal, init_db
from .models import Document
from .models.document import STATUS_FAILED, STATUS_PROCESSING
from .routes import documents


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    # Tác vụ nền bị mất khi service khởi động lại -> đánh dấu lỗi để người dùng bấm đọc lại
    with SessionLocal() as db:
        db.execute(update(Document).where(Document.status == STATUS_PROCESSING).values(
            status=STATUS_FAILED, progress=0,
            error_message="Bị gián đoạn do service khởi động lại. Hãy đọc lại tài liệu."))
        db.commit()
    yield


app = FastAPI(
    title="Document Service",
    version="1.0.0",
    description="Tiếp nhận, lưu trữ, quản lý và xử lý (parse) tài liệu học tập; chuyển nội dung sang Knowledge Service.",
    lifespan=lifespan,
)
app.include_router(documents.router)


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok", "service": "document-service"}
