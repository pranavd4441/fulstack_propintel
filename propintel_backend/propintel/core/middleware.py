"""
core/middleware.py

Request logging middleware.

Attaches a short unique request_id to every incoming request so logs
can be correlated across the dispatcher, service layer, and module layer.
The ID is also returned in the X-Request-ID response header so clients
can quote it when reporting issues.
"""
from __future__ import annotations

import logging
import time

from core.utils import generate_request_id

logger = logging.getLogger("propintel.requests")


class RequestLoggingMiddleware:
    """
    Lightweight structured request logger.

    Logs: method, path, request_id, status_code, and wall-clock duration.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request_id = generate_request_id()
        request.request_id = request_id

        start = time.monotonic()

        response = self.get_response(request)

        duration_ms = round((time.monotonic() - start) * 1000, 2)
        response["X-Request-ID"] = request_id

        logger.info(
            "method=%s path=%s status=%s duration_ms=%s request_id=%s",
            request.method,
            request.path,
            response.status_code,
            duration_ms,
            request_id,
        )

        return response
