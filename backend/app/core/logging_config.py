import logging
import sys
import time
import uuid
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] [%(name)s] [ReqID: %(request_id)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)

# Custom log filter to inject request_id
class RequestIdFilter(logging.Filter):
    def __init__(self):
        super().__init__()
        self.request_id = "-"

    def filter(self, record):
        if not hasattr(record, "request_id"):
            record.request_id = getattr(record, "request_id", "-")
        return True


logger = logging.getLogger("yadav_stays")
logger.addFilter(RequestIdFilter())


class RequestIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        req_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.state.request_id = req_id
        start_time = time.time()

        response = await call_next(request)
        process_time = (time.time() - start_time) * 1000
        response.headers["X-Request-ID"] = req_id
        response.headers["X-Response-Time-Ms"] = f"{process_time:.2f}"

        # Safe logging without credentials or sensitive payloads
        path = request.url.path
        if not path.endswith(("/health", "/readiness", "/favicon.ico")):
            logger.info(
                f"{request.method} {path} status={response.status_code} took={process_time:.2f}ms",
                extra={"request_id": req_id},
            )
        return response
