from __future__ import annotations

import asyncio
import time
from http.client import HTTPResponse
from typing import Iterable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from fastapi import FastAPI, HTTPException, Request as FastAPIRequest, Response

from app.config import get_settings
from app.signing import build_signature, build_timestamp


app = FastAPI(title="GMO Coin API Proxy", version="0.1.0")

HOP_BY_HOP_HEADERS = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailers",
    "transfer-encoding",
    "upgrade",
    "host",
    "content-length",
}

REQUESTS_PER_SECOND = 20.0


class RateLimiter:
    def __init__(self, rate: float, capacity: float | None = None) -> None:
        self.rate = rate
        self.capacity = capacity if capacity is not None else rate
        self.tokens = self.capacity
        self.updated_at = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        while True:
            async with self._lock:
                now = time.monotonic()
                elapsed = now - self.updated_at
                self.updated_at = now
                self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)

                if self.tokens >= 1:
                    self.tokens -= 1
                    return

                wait_seconds = (1 - self.tokens) / self.rate

            await asyncio.sleep(wait_seconds)


PUBLIC_RATE_LIMITER = RateLimiter(rate=REQUESTS_PER_SECOND)
PRIVATE_RATE_LIMITER = RateLimiter(rate=REQUESTS_PER_SECOND)


def build_target_url(base_url: str, path: str, query_params: Iterable[tuple[str, str]]) -> str:
    normalized_path = path.lstrip("/")
    target_url = f"{base_url}/v1/{normalized_path}"

    query_string = urlencode(list(query_params), doseq=True)
    if query_string:
        return f"{target_url}?{query_string}"

    return target_url


def build_upstream_headers(request: FastAPIRequest) -> dict[str, str]:
    headers: dict[str, str] = {}
    for key, value in request.headers.items():
        if key.lower() in HOP_BY_HOP_HEADERS:
            continue
        headers[key] = value
    return headers


def build_private_auth_headers(method: str, path_with_version: str, body: bytes) -> dict[str, str]:
    settings = get_settings()

    if not settings.api_key or not settings.api_secret:
        raise HTTPException(
            status_code=500,
            detail="GMO_API_KEY and GMO_API_SECRET must be set for private routes.",
        )

    timestamp = build_timestamp()
    signature = build_signature(
        secret_key=settings.api_secret,
        timestamp=timestamp,
        method=method,
        path=path_with_version,
        body=body,
    )

    return {
        "API-KEY": settings.api_key,
        "API-TIMESTAMP": timestamp,
        "API-SIGN": signature,
    }


def response_from_upstream(upstream: HTTPResponse) -> Response:
    raw_body = upstream.read()
    response_headers = {
        key: value
        for key, value in upstream.headers.items()
        if key.lower() not in HOP_BY_HOP_HEADERS
    }
    media_type = upstream.headers.get_content_type()
    return Response(
        content=raw_body,
        status_code=upstream.status,
        headers=response_headers,
        media_type=media_type,
    )


async def proxy_request(request: FastAPIRequest, base_url: str, is_private: bool, path: str) -> Response:
    limiter = PRIVATE_RATE_LIMITER if is_private else PUBLIC_RATE_LIMITER
    await limiter.acquire()

    method = request.method.upper()
    query_items = list(request.query_params.multi_items())
    body = await request.body()

    upstream_headers = build_upstream_headers(request)
    upstream_headers.setdefault("Accept", "application/json")

    if body:
        upstream_headers.setdefault("Content-Type", request.headers.get("content-type", "application/json"))

    path_with_version = f"/v1/{path.lstrip('/')}"
    target_url = build_target_url(base_url=base_url, path=path, query_params=query_items)

    if is_private:
        upstream_headers.update(build_private_auth_headers(method=method, path_with_version=path_with_version, body=body))

    upstream_request = Request(
        url=target_url,
        data=body if body else None,
        headers=upstream_headers,
        method=method,
    )

    try:
        with urlopen(upstream_request, timeout=get_settings().timeout_seconds) as upstream_response:
            return response_from_upstream(upstream_response)
    except HTTPError as exc:
        return Response(
            content=exc.read(),
            status_code=exc.code,
            media_type=exc.headers.get_content_type() if exc.headers else "application/json",
        )
    except URLError as exc:
        raise HTTPException(status_code=502, detail=f"Upstream request failed: {exc.reason}") from exc


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.api_route("/public/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def public_proxy(path: str, request: FastAPIRequest) -> Response:
    settings = get_settings()
    return await proxy_request(request=request, base_url=settings.public_base_url, is_private=False, path=path)


@app.api_route("/private/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def private_proxy(path: str, request: FastAPIRequest) -> Response:
    settings = get_settings()
    return await proxy_request(request=request, base_url=settings.private_base_url, is_private=True, path=path)


@app.get("/")
async def root() -> dict[str, object]:
    settings = get_settings()
    return {
        "name": app.title,
        "public_base_url": settings.public_base_url,
        "private_base_url": settings.private_base_url,
        "routes": {
            "health": "/healthz",
            "public_proxy": "/public/{path}",
            "private_proxy": "/private/{path}",
        },
    }
