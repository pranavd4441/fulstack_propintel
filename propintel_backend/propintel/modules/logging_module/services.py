"""
modules/logging_module/services.py

Logging module — structured audit and error logging.

Registered actions
------------------
    logging_module.log_event    — persist a custom audit event
    logging_module.get_logs     — retrieve recent logs (admin only)
"""
from __future__ import annotations
import logging
from datetime import datetime
from router.dispatcher import dispatcher

logger = logging.getLogger("propintel.logging_module.services")


@dispatcher.register("logging_module", "log_event")
def handle_log_event(params: dict) -> dict:
    """
    Persist a custom audit event.
    Expected params: event_type (str), description (str), metadata (dict, optional)
    """
    user        = params.get("_user", {})
    event_type  = params.get("event_type", "UNKNOWN")
    description = params.get("description", "")
    metadata    = {k: v for k, v in params.items() if not k.startswith("_")}

    logger.info(
        "AUDIT event_type=%s user=%s description=%s metadata=%s",
        event_type,
        user.get("username"),
        description,
        metadata,
    )
    # TODO: Persist to AuditLog Django model for querying
    return {
        "logged": True,
        "event_type": event_type,
        "timestamp": datetime.utcnow().isoformat(),
    }


@dispatcher.register("logging_module", "get_logs")
def handle_get_logs(params: dict) -> dict:
    """
    Retrieve recent audit logs (admin only — enforce in view or here).
    Expected params: limit (int, default 50), event_type (str, optional)
    """
    user = params.get("_user", {})
    if not user.get("is_staff"):
        from core.exceptions import AuthError
        raise AuthError("Only admin users can retrieve logs.")

    # TODO: Query AuditLog model
    return {
        "status": "not_implemented",
        "message": "Log retrieval from DB not yet wired. Check server log files.",
    }
