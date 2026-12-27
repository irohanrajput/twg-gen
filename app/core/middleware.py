from time import perf_counter
from uuid import uuid4

from fastapi import Request, status
from fastapi.responses import JSONResponse

from app.core.constants import MS_PER_SECOND, SERVER_ERROR
from app.core.logs import current_request_id, log_error, log_event


async def log_requests(request: Request, call_next):
    request_id = uuid4().hex
    current_request_id.set(request_id)
    request.state.user_id = None
    started_at = perf_counter()

    try:
        response = await call_next(request)
    except Exception:
        log_error("unhandled_error")
        response = JSONResponse(
            {"detail": SERVER_ERROR, "request_id": request_id},
            status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    response.headers["X-Request-ID"] = request_id
    log_event(
        "request_finished",
        method=request.method,
        path=request.url.path,
        status=response.status_code,
        duration_ms=round((perf_counter() - started_at) * MS_PER_SECOND, 1),
        user_id=request.state.user_id,
    )
    return response
