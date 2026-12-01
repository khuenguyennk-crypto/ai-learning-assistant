"""Chuyển tiếp (reverse proxy) request sang service đích, hỗ trợ cả streaming (SSE, tải file)."""

import httpx
from fastapi import Request, Response
from fastapi.responses import JSONResponse, StreamingResponse
from starlette.background import BackgroundTask

# Header "hop-by-hop" không được chuyển tiếp
HOP_HEADERS = {
    "connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailers",
    "transfer-encoding", "upgrade", "host", "content-length",
}
# Không cho client tự gắn danh tính: Gateway sẽ gắn X-User-Id sau khi kiểm tra JWT
DROP_REQUEST_HEADERS = HOP_HEADERS | {"authorization", "x-user-id"}

client = httpx.AsyncClient(timeout=httpx.Timeout(connect=10, read=300, write=120, pool=10))


async def forward(request: Request, base_url: str, upstream_path: str, user_id: int | None = None):
    headers = {k: v for k, v in request.headers.items() if k.lower() not in DROP_REQUEST_HEADERS}
    if user_id is not None:
        headers["X-User-Id"] = str(user_id)

    upstream_request = client.build_request(
        request.method,
        f"{base_url}{upstream_path}",
        params=request.query_params.multi_items(),
        headers=headers,
        content=await request.body(),
    )
    try:
        upstream = await client.send(upstream_request, stream=True)
    except httpx.ConnectError:
        return JSONResponse({"detail": "Service tạm thời không khả dụng."}, status_code=503)
    except httpx.TimeoutException:
        return JSONResponse({"detail": "Service phản hồi quá chậm."}, status_code=504)

    if upstream.status_code in (204, 304):
        await upstream.aclose()
        return Response(status_code=upstream.status_code)

    response_headers = {k: v for k, v in upstream.headers.items() if k.lower() not in HOP_HEADERS}
    return StreamingResponse(
        upstream.aiter_raw(),
        status_code=upstream.status_code,
        headers=response_headers,
        background=BackgroundTask(upstream.aclose),
    )
