"""
modules/auth/services.py
Auth-related dispatcher actions (future: RBAC checks, token revocation, etc.)
"""
from router.dispatcher import dispatcher
import logging

logger = logging.getLogger("propintel.auth.services")


@dispatcher.register("auth", "whoami")
def handle_whoami(params: dict) -> dict:
    """Return the calling user's identity. Useful for client-side debugging."""
    user = params.get("_user", {})
    return {
        "id":       user.get("id"),
        "username": user.get("username"),
        "is_staff": user.get("is_staff"),
    }
