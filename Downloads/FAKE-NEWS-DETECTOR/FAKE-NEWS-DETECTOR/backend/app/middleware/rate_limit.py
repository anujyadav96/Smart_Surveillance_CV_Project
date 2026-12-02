import time
from collections import defaultdict, deque

from fastapi import Request
from fastapi.responses import JSONResponse

from app.config import settings

_hits: dict[tuple[str, str], deque] = defaultdict(deque)
WINDOW = 60.0


def _bucket(path: str) -> tuple[str, int]:
    if path.startswith("/api/auth/"):
        return "auth", settings.rate_limit_auth
    if path.startswith("/api/news/analyze"):
        return "analyze", settings.rate_limit_analyze
    return "default", settings.rate_limit_default


def reset() -> None:
    _hits.clear()


async def rate_limit_middleware(request: Request, call_next):
    if not settings.rate_limit_enabled or request.method == "OPTIONS" or not request.url.path.startswith("/api/"):
        return await call_next(request)
    name, limit = _bucket(request.url.path)
    ip = request.client.host if request.client else "unknown"
    q = _hits[(ip, name)]
    now = time.monotonic()
    while q and now - q[0] > WINDOW:
        q.popleft()
    if len(q) >= limit:
        retry = int(WINDOW - (now - q[0])) + 1
        return JSONResponse({"detail": "Too many requests. Please slow down."}, status_code=429, headers={"Retry-After": str(retry)})
    q.append(now)
    return await call_next(request)
