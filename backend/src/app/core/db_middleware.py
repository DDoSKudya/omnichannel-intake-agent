from collections.abc import Awaitable, Callable

from starlette.requests import Request
from starlette.responses import Response

from app.core.db import session_scope

_LIVENESS_PATH = "/api/v1/health"


async def db_session_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    if request.url.path == _LIVENESS_PATH:
        return await call_next(request)

    with session_scope():
        return await call_next(request)
