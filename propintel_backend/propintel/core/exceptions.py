"""
core/exceptions.py

Custom exception handler for DRF + custom exception classes.

Every unhandled exception that bubbles up to a DRF view is caught here
and reformatted into the standard PropIntel JSON envelope so the client
always receives a predictable shape — even on 500s.
"""
from __future__ import annotations

import logging

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

logger = logging.getLogger("propintel.core")


# ─── DRF exception handler override ──────────────────────────────────────────

def custom_exception_handler(exc: Exception, context: dict) -> Response:
    """
    Called by DRF for every exception raised inside a view.

    1. Lets DRF handle it first (covers 4xx validation errors, auth errors).
    2. Wraps the result in the standard envelope.
    3. Falls back to a generic 500 if DRF couldn't handle it.
    """
    response = drf_exception_handler(exc, context)

    if response is not None:
        # DRF handled it — wrap in our envelope
        original_data = response.data
        response.data = {
            "status": "error",
            "message": _extract_message(original_data),
            "data": None,
            "errors": original_data,
        }
    else:
        # Unhandled exception — log it and return a safe 500
        logger.exception("Unhandled exception in view: %s", exc)
        response = Response(
            {
                "status": "error",
                "message": "An internal server error occurred.",
                "data": None,
                "errors": str(exc),
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    return response


def _extract_message(data) -> str:
    """Pull a human-readable message from DRF's error data."""
    if isinstance(data, dict):
        # DRF puts non_field_errors or detail at top level
        if "detail" in data:
            return str(data["detail"])
        if "non_field_errors" in data:
            return str(data["non_field_errors"][0])
        return "Validation error"
    if isinstance(data, list):
        return str(data[0]) if data else "Error"
    return str(data)


# ─── Custom exception classes ─────────────────────────────────────────────────

class PropIntelBaseException(Exception):
    """Base class for all PropIntel domain exceptions."""
    default_message = "An error occurred."
    default_code = status.HTTP_500_INTERNAL_SERVER_ERROR

    def __init__(self, message: str | None = None, code: int | None = None):
        self.message = message or self.default_message
        self.code = code or self.default_code
        super().__init__(self.message)


class ModuleNotFoundError(PropIntelBaseException):
    """Raised when the dispatcher cannot find the requested module."""
    default_message = "Module not registered."
    default_code = status.HTTP_404_NOT_FOUND


class ActionNotFoundError(PropIntelBaseException):
    """Raised when the dispatcher finds the module but not the action."""
    default_message = "Action not registered for this module."
    default_code = status.HTTP_404_NOT_FOUND


class ScraperError(PropIntelBaseException):
    """Raised when a scraper operation fails."""
    default_message = "Scraper operation failed."
    default_code = status.HTTP_502_BAD_GATEWAY


class RiskEngineError(PropIntelBaseException):
    """Raised when the risk engine encounters an unexpected state."""
    default_message = "Risk engine calculation failed."
    default_code = status.HTTP_500_INTERNAL_SERVER_ERROR


class AuthError(PropIntelBaseException):
    """Raised for domain-level auth failures (not covered by DRF)."""
    default_message = "Authentication failed."
    default_code = status.HTTP_401_UNAUTHORIZED
