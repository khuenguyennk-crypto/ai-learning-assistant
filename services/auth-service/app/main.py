from contextlib import asynccontextmanager

from fastapi import FastAPI

from .database import init_db
from .routes import auth


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Auth Service",
    version="1.0.0",
    description="Đăng ký / đăng nhập (email hoặc Google OAuth) và cấp JWT.",
    lifespan=lifespan,
)
app.include_router(auth.router)


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok", "service": "auth-service"}
