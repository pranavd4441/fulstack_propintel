"""
router/apps.py

The RouterConfig's ready() hook is the single place that imports every
module's services.py.  This causes all @dispatcher.register decorators to
execute, populating the dispatcher's registry before the first request.

Adding a new module
-------------------
1. Create modules/<name>/services.py with @dispatcher.register decorators.
2. Add the import line below inside ready().
That's it — no other core file changes.
"""
import logging

from django.apps import AppConfig

logger = logging.getLogger("propintel.router")


class RouterConfig(AppConfig):
    name = "router"
    verbose_name = "PropIntel Router"

    def ready(self):
        """Import all module services so their handlers get registered."""
        logger.info("RouterConfig.ready(): loading module services...")

        _safe_import("modules.property.services", "property")
        _safe_import("modules.scraper.services", "scraper")
        _safe_import("modules.risk_engine.services", "risk_engine")
        _safe_import("modules.ai.services", "ai")
        _safe_import("modules.auth.services", "auth")
        _safe_import("modules.logging_module.services", "logging_module")
        _safe_import("modules.file_handling.services", "file_handling")
        _safe_import("modules.notification.services", "notification")

        from router.dispatcher import dispatcher
        logger.info("Dispatcher registry loaded: %s", dispatcher.describe())


def _safe_import(module_path: str, label: str) -> None:
    """Import a module; log a warning (not an error) if it's missing."""
    try:
        __import__(module_path)
        logger.debug("Loaded service module: %s", module_path)
    except ImportError as exc:
        logger.warning("Could not load service module '%s' (%s): %s", label, module_path, exc)
