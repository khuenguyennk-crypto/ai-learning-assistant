import asyncio
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from proxy import client
from routes import auth, chat, documents, knowledge, subjects

SERVICES = {
    "auth-service": settings.auth_service_url,
    "learning-service": settings.learning_service_url,
    "document-service": settings.document_service_url,
    "knowledge-service": settings.knowledge_service_url,
    "ai-assistant-service": settings.assistant_service_url,
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await client.aclose()


app = FastAPI(
    title="AI Learning Assistant - API Gateway",
    version="1.0.0",
    description=(
        "Điểm vào duy nhất của hệ thống. Gateway xác thực JWT, gắn header `X-User-Id` rồi chuyển tiếp request "
        "tới các microservice. Schema chi tiết (request/response) xem Swagger của từng service (cổng 8001-8005)."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

for module in (auth, subjects, documents, knowledge, chat):
    app.include_router(module.router)


async def _check(name: str, url: str) -> tuple[str, str]:
    try:
        response = await client.get(f"{url}/health", timeout=5)
        return name, "ok" if response.status_code == 200 else f"http {response.status_code}"
    except httpx.HTTPError:
        return name, "down"


@app.get("/api/health", tags=["Health"], summary="Tình trạng các service")
async def health():
    results = dict(await asyncio.gather(*(_check(n, u) for n, u in SERVICES.items())))
    return {"status": "ok" if all(v == "ok" for v in results.values()) else "degraded", "services": results}
