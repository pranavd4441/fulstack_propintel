"""
router/dispatcher.py

The Dispatcher is the brain of PropIntel.

It maintains a two-level registry:

    {
        "scraper": {
            "fetch_712":  <callable>,
            "fetch_igr":  <callable>,
        },
        "risk_engine": {
            "calculate":  <callable>,
        },
        ...
    }

Every service callable must accept a single `params: dict` argument and
return a plain Python dict (which the API layer wraps in the standard
response envelope).

Registration is done via the `@dispatcher.register` decorator inside each
module's `services.py`.  No core file needs to change when a new module or
action is added.

Usage
-----
# In a module's services.py:
from router.dispatcher import dispatcher

@dispatcher.register("scraper", "fetch_712")
def handle_fetch_712(params: dict) -> dict:
    ...

# In the API view:
from router.dispatcher import dispatcher
result = dispatcher.dispatch(module="scraper", action="fetch_712", params={...})
"""
from __future__ import annotations

import logging
from typing import Any, Callable

from core.exceptions import ModuleNotFoundError, ActionNotFoundError

logger = logging.getLogger("propintel.dispatcher")

# Type alias for a service handler
Handler = Callable[[dict], dict]


class Dispatcher:
    """
    Central action registry and dispatcher.

    Thread-safe for reads (handlers are registered at import time and never
    mutated afterward).  If you need dynamic registration at runtime, add a
    threading.Lock around _registry writes.
    """

    def __init__(self):
        # _registry[module_name][action_name] = handler callable
        self._registry: dict[str, dict[str, Handler]] = {}

    # ─── Registration ─────────────────────────────────────────────────────────

    def register(self, module: str, action: str):
        """
        Decorator that registers a callable under (module, action).

        Example
        -------
        @dispatcher.register("scraper", "fetch_712")
        def handle_fetch_712(params: dict) -> dict:
            ...
        """
        def decorator(func: Handler) -> Handler:
            if module not in self._registry:
                self._registry[module] = {}

            if action in self._registry[module]:
                logger.warning(
                    "Overwriting existing handler for %s.%s with %s",
                    module, action, func.__qualname__,
                )

            self._registry[module][action] = func
            logger.debug("Registered handler: %s.%s -> %s", module, action, func.__qualname__)
            return func

        return decorator

    def register_bulk(self, module: str, actions: dict[str, Handler]) -> None:
        """
        Register multiple actions for a module at once.

        Useful for programmatic registration without decorators.
        """
        for action, handler in actions.items():
            if module not in self._registry:
                self._registry[module] = {}
            self._registry[module][action] = handler
            logger.debug("Bulk-registered: %s.%s", module, action)

    # ─── Dispatch ─────────────────────────────────────────────────────────────

    def dispatch(self, *, module: str, action: str, params: dict) -> Any:
        """
        Route a request to the appropriate handler and return its result.

        Raises
        ------
        ModuleNotFoundError  — if `module` has no registered actions.
        ActionNotFoundError  — if `action` is not registered under `module`.

        Any exception raised by the handler itself propagates upward;
        the API view's exception handler will catch it.
        """
        logger.info("Dispatching: module=%s action=%s", module, action)

        if module not in self._registry:
            available = list(self._registry.keys())
            logger.warning("Unknown module '%s'. Available: %s", module, available)
            raise ModuleNotFoundError(
                f"Module '{module}' is not registered. Available modules: {available}"
            )

        if action not in self._registry[module]:
            available = list(self._registry[module].keys())
            logger.warning(
                "Unknown action '%s' for module '%s'. Available: %s",
                action, module, available,
            )
            raise ActionNotFoundError(
                f"Action '{action}' is not registered under module '{module}'. "
                f"Available actions: {available}"
            )

        handler = self._registry[module][action]

        try:
            result = handler(params)
        except (ModuleNotFoundError, ActionNotFoundError):
            raise
        except Exception as exc:
            logger.exception(
                "Handler %s.%s raised an unhandled exception: %s",
                module, action, exc,
            )
            raise

        logger.info("Dispatch complete: module=%s action=%s", module, action)
        return result

    # ─── Introspection ────────────────────────────────────────────────────────

    def list_modules(self) -> list[str]:
        """Return all registered module names."""
        return list(self._registry.keys())

    def list_actions(self, module: str) -> list[str]:
        """Return all registered action names for a module."""
        return list(self._registry.get(module, {}).keys())

    def describe(self) -> dict[str, list[str]]:
        """Return the full registry map {module: [action, ...]}."""
        return {mod: list(actions.keys()) for mod, actions in self._registry.items()}


# ─── Singleton ────────────────────────────────────────────────────────────────
# Import this instance everywhere.  Never instantiate Dispatcher directly.
dispatcher = Dispatcher()
