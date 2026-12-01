from contextlib import asynccontextmanager

from fastapi import FastAPI

from .database import init_db
from .routes import subjects


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Learning Service",
    version="1.0.0",
    description="Quản lý môn học (xem, thêm, sửa, xóa). Mỗi môn thuộc về một người dùng.",
    lifespan=lifespan,
)
app.include_router(subjects.router)


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok", "service": "learning-service"}
