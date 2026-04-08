"""
core/utils.py

Utility functions shared across the entire backend.
The most important export is `build_response`, which enforces the
standard JSON envelope that every API endpoint must return:

    {
        "status": "success" | "error",
        "message": "Human-readable description",
        "data": { ... } | null,
        "errors": null | { ... } | "string"
    }
"""
from __future__ import annotations

import logging
import uuid
from typing import Any

from rest_framework import status
from rest_framework.response import Response

logger = logging.getLogger("propintel.core")


# ─── Standard response builder ────────────────────────────────────────────────

def build_response(
    *,
    status_str: str = "success",
    message: str = "",
    data: Any = None,
    errors: Any = None,
    http_status: int = status.HTTP_200_OK,
) -> Response:
    """
    Return a DRF Response with the canonical PropIntel envelope.

    Usage
    -----
    return build_response(
        message="Data fetched successfully",
        data=result,
        http_status=status.HTTP_200_OK,
    )
    """
    payload = {
        "status": status_str,
        "message": message,
        "data": data,
        "errors": errors,
    }
    return Response(payload, status=http_status)


def success_response(message: str, data: Any = None, http_status: int = 200) -> Response:
    """Shorthand for a successful response."""
    return build_response(
        status_str="success",
        message=message,
        data=data,
        http_status=http_status,
    )


def error_response(
    message: str,
    errors: Any = None,
    http_status: int = status.HTTP_400_BAD_REQUEST,
) -> Response:
    """Shorthand for an error response."""
    return build_response(
        status_str="error",
        message=message,
        errors=errors,
        http_status=http_status,
    )


# ─── Helpers ──────────────────────────────────────────────────────────────────

def generate_request_id() -> str:
    """Generate a short unique request ID for tracing."""
    return str(uuid.uuid4()).replace("-", "")[:12]


def safe_get(d: dict, *keys, default=None):
    """
    Safely traverse nested dicts without raising KeyError.

    Example
    -------
    safe_get(data, "params", "district", default="")
    """
    for key in keys:
        if not isinstance(d, dict):
            return default
        d = d.get(key, default)
    return d
