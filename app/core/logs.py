import json
import logging
from contextvars import ContextVar
from datetime import UTC, datetime
from time import perf_counter
from uuid import uuid4

from fastapi import status
from fastapi.responses import JSONResponse

from app.core.config import settings

logger = logging.getLogger(__name__)
current_request_id = ContextVar("current_request_id", default=None)


class JsonFormatter(logging.Formatter):
    def format(self, record):
        entry = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": current_request_id.get(),
        }
        entry |= getattr(record, "fields", {})
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry, default=str)


def configure_logging():
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logging.basicConfig(level=logging.WARNING, handlers=[handler], force=True)
    logging.getLogger("app").setLevel(settings.log_level)

    server_logger = logging.getLogger("uvicorn")
    server_logger.handlers.clear()
    server_logger.propagate = True
    logging.getLogger("uvicorn.access").disabled = True


class RequestLogMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = uuid4().hex
        context = current_request_id.set(request_id)
        state = scope.setdefault("state", {})
        started_at = perf_counter()
        status_code = None

        async def send_with_request_id(message):
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
                message["headers"] = [
                    *message.get("headers", []),
                    (b"x-request-id", request_id.encode()),
                ]
            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        except Exception:
            logger.exception("unhandled_error")
            if status_code is not None:
                raise
            response = JSONResponse(
                {"detail": "Something went wrong", "request_id": request_id},
                status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
            await response(scope, receive, send_with_request_id)
        finally:
            fields = {
                "method": scope["method"],
                "path": scope["path"],
                "status": status_code,
                "duration_ms": round((perf_counter() - started_at) * 1000, 1),
                "user_id": state.get("user_id"),
            }
            logger.info("request_finished", extra={"fields": fields})
            current_request_id.reset(context)
