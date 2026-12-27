import json
import logging
from contextvars import ContextVar
from datetime import UTC, datetime

from app.core.config import settings

logger = logging.getLogger(__name__)
current_request_id = ContextVar("current_request_id", default=None)


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": current_request_id.get(),
        }
        if hasattr(record, "fields"):
            entry.update(record.fields)
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry, default=str)


def configure_logging() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logging.basicConfig(level=logging.WARNING, handlers=[handler], force=True)
    logging.getLogger("app").setLevel(settings.log_level)

    server_logger = logging.getLogger("uvicorn")
    server_logger.handlers.clear()
    server_logger.propagate = True
    logging.getLogger("uvicorn.access").disabled = True


def log_event(message: str, **fields) -> None:
    logger.info(message, extra={"fields": fields})


def log_warning(message: str, **fields) -> None:
    logger.warning(message, extra={"fields": fields})


def log_error(message: str) -> None:
    logger.exception(message)
