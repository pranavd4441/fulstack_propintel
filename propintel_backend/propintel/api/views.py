"""
api/views.py

Three endpoints:

    POST /api/v1/process/
        The unified entry point.  Validates input, dispatches to the
        correct module handler, and returns the standard response envelope.

    GET /api/v1/health/
        Health-check endpoint (no auth required).  Returns 200 OK if the
        Django app is running.

    GET /api/v1/registry/
        Returns the full dispatcher registry (admin-only).  Useful for
        debugging and for frontend clients that want to discover available
        modules/actions dynamically.
"""
from __future__ import annotations

import logging

from rest_framework import status
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.request import Request
from rest_framework.views import APIView

from api.serializers import ProcessRequestSerializer
from core.exceptions import ModuleNotFoundError, ActionNotFoundError, PropIntelBaseException
from core.utils import success_response, error_response
from router.dispatcher import dispatcher

logger = logging.getLogger("propintel.api")


class ProcessView(APIView):
    """
    POST /api/v1/process/

    The single entry point for all module operations.

    Request body
    ------------
    {
        "module":  "scraper",
        "action":  "fetch_712",
        "params":  { "district": "Pune", "taluka": "Haveli", "village": "Nanded", "survey_number": "123" }
    }

    Response
    --------
    {
        "status":  "success",
        "message": "Data fetched successfully",
        "data":    { ... },
        "errors":  null
    }
    """
    permission_classes = [AllowAny]
    
    # Actions that don't require authentication (demo/lookup endpoints)
    UNAUTHENTICATED_ACTIONS = {
        ("scraper", "get_districts"),
        ("scraper", "get_talukas"),
        ("scraper", "get_villages"),
    }

    def post(self, request: Request) -> ...:
        serializer = ProcessRequestSerializer(data=request.data)

        if not serializer.is_valid():
            return error_response(
                message="Invalid request format.",
                errors=serializer.errors,
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        module = serializer.validated_data["module"]
        action = serializer.validated_data["action"]
        params = serializer.validated_data["params"]

        # Check if this action requires authentication
        if (module, action) not in self.UNAUTHENTICATED_ACTIONS:
            if not request.user or not request.user.is_authenticated:
                return error_response(
                    message="Authentication credentials were not provided.",
                    errors={"detail": "Authentication credentials were not provided."},
                    http_status=status.HTTP_401_UNAUTHORIZED,
                )

        # Attach the authenticated user to params so handlers can use it
        # for audit logging or role checks without needing the request object.
        # For unauthenticated requests, _user will be None
        if request.user and request.user.is_authenticated:
            params["_user"] = {
                "id": request.user.id,
                "username": request.user.username,
                "is_staff": request.user.is_staff,
            }
        else:
            params["_user"] = {"id": None, "username": "anonymous", "is_staff": False}
        
        params["_request_id"] = getattr(request, "request_id", None)

        logger.info(
            "ProcessView: user=%s module=%s action=%s request_id=%s",
            params["_user"].get("username"), module, action, params.get("_request_id"),
        )

        try:
            result = dispatcher.dispatch(module=module, action=action, params=params)
        except ModuleNotFoundError as exc:
            return error_response(str(exc.message), http_status=exc.code)
        except ActionNotFoundError as exc:
            return error_response(str(exc.message), http_status=exc.code)
        except PropIntelBaseException as exc:
            logger.warning("Domain error in %s.%s: %s", module, action, exc.message)
            return error_response(str(exc.message), http_status=exc.code)
        except Exception as exc:
            logger.exception("Unexpected error in %s.%s: %s", module, action, exc)
            return error_response(
                "An unexpected error occurred. Please check server logs.",
                http_status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return success_response(
            message=f"{module}.{action} executed successfully.",
            data=result,
        )


class HealthView(APIView):
    """GET /api/v1/health/ — unauthenticated uptime check."""
    permission_classes = [AllowAny]

    def get(self, request: Request) -> ...:
        return success_response(message="PropIntel API is running.", data={"healthy": True})


class RegistryView(APIView):
    """
    GET /api/v1/registry/ — returns the dispatcher's full registry.
    Restricted to admin users.
    """
    permission_classes = [IsAdminUser]

    def get(self, request: Request) -> ...:
        return success_response(
            message="Dispatcher registry.",
            data=dispatcher.describe(),
        )
