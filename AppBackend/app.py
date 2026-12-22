"""App-facing HTTPS gateway.

The iOS client talks to this service only. Provider keys stay in the upstream
research service environment and never enter the app binary.
"""
from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import urljoin

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import Response
from starlette.middleware.base import BaseHTTPMiddleware


# Load only the colocated server-side file. It is ignored by Git and never
# bundled into the app or the website frontend.
load_dotenv(Path(__file__).with_name(".env"), override=False)

UPSTREAM_BASE_URL = os.getenv("BUFFETT_APP_UPSTREAM_URL", "https://macmini.blog").rstrip("/")
PUBLIC_HOST = os.getenv("BUFFETT_APP_PUBLIC_HOST", "").strip().lower()
UPSTREAM_TIMEOUT = float(os.getenv("BUFFETT_APP_UPSTREAM_TIMEOUT", "180"))
MAX_BODY_BYTES = 21 * 1024 * 1024

# The App only needs these existing research endpoints. An explicit allowlist
# prevents this gateway from becoming a general-purpose proxy.
_ALLOWED_PREFIXES = (
    "research/",
    "watch/",
    "decisions/",
)
_ALLOWED_EXACT = {"home", "find", "report", "ask", "decisions", "context", "upload"}

app = FastAPI(title="Buffett AI App API", docs_url=None, redoc_url=None)
if PUBLIC_HOST:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=[PUBLIC_HOST])


class RequestSizeMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length and content_length.isdigit() and int(content_length) > MAX_BODY_BYTES:
            return Response("Request body is too large", status_code=413)
        return await call_next(request)


app.add_middleware(RequestSizeMiddleware)


def _allowed(path: str) -> bool:
    return path in _ALLOWED_EXACT or any(path.startswith(prefix) for prefix in _ALLOWED_PREFIXES if prefix.endswith("/"))


def _upstream_url(path: str, query: str) -> str:
    # urljoin keeps the configured origin while ensuring the path cannot escape
    # through a leading slash or a user-provided scheme.
    target = urljoin(UPSTREAM_BASE_URL + "/", "api/" + path.lstrip("/"))
    return target + ("?" + query if query else "")


@app.get("/health")
async def health():
    return {"service": "buffett-ai-app-api", "ready": True}


@app.api_route("/api/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def proxy(path: str, request: Request):
    if not _allowed(path):
        return Response("Endpoint is not available through the App API", status_code=404)

    body = await request.body()
    headers = {}
    for name in ("accept", "content-type", "content-encoding"):
        value = request.headers.get(name)
        if value:
            headers[name] = value
    headers["X-Buffett-Client"] = "ios"

    try:
        async with httpx.AsyncClient(timeout=UPSTREAM_TIMEOUT, follow_redirects=False, trust_env=False) as client:
            upstream = await client.request(
                request.method,
                _upstream_url(path, request.url.query),
                headers=headers,
                content=body,
            )
    except httpx.TimeoutException:
        return Response("研究服务响应超时，请稍后重试。", status_code=504, media_type="text/plain; charset=utf-8")
    except httpx.HTTPError:
        return Response("研究服务暂时无法连接，请稍后重试。", status_code=502, media_type="text/plain; charset=utf-8")

    # httpx transparently decodes upstream gzip/br responses. Forwarding the
    # stale content-encoding header would make clients try to decode them a
    # second time and fail on otherwise valid JSON.
    response_headers = {}
    for name in ("content-type",):
        value = upstream.headers.get(name)
        if value:
            response_headers[name] = value
    response_headers["Cache-Control"] = "no-store"
    response_headers["X-Content-Type-Options"] = "nosniff"
    return Response(
        content=upstream.content,
        status_code=upstream.status_code,
        headers=response_headers,
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=int(os.getenv("BUFFETT_APP_PORT", "3117")))
