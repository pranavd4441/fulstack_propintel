"""
modules/risk_engine/services.py

Risk Engine module service layer.

Registered actions
------------------
    risk_engine.calculate       — run full risk scoring
    risk_engine.describe_rules  — return all rule definitions (introspection)
"""
from __future__ import annotations

import logging

from router.dispatcher import dispatcher
from modules.risk_engine.engine import calculate_risk, RULE_REGISTRY

logger = logging.getLogger("propintel.risk_engine.services")


@dispatcher.register("risk_engine", "calculate")
def handle_calculate(params: dict) -> dict:
    """
    Run the risk engine against the provided property data.

    The `params` dict is passed directly to the engine.
    Strip internal meta-keys (_user, _request_id) before scoring.
    """
    # Remove dispatcher-injected meta keys — they're not property data
    data = {k: v for k, v in params.items() if not k.startswith("_")}

    logger.info(
        "handle_calculate: user=%s data_keys=%s",
        params.get("_user", {}).get("username"),
        list(data.keys()),
    )

    return calculate_risk(data)


@dispatcher.register("risk_engine", "describe_rules")
def handle_describe_rules(params: dict) -> dict:
    """
    Return the list of all registered rules and their weights.
    Useful for frontend rule-browser UI.
    """
    rules = [
        {
            "rule_id":     fn.__name__.replace("rule_", "").upper(),
            "function":    fn.__name__,
            "description": (fn.__doc__ or "").strip().split("\n")[0],
        }
        for fn in RULE_REGISTRY
    ]
    return {"rules": rules, "total": len(rules)}


# ─── Backwards-compatibility alias ───────────────────────────────────────────
# Your existing test_risk_engine.py imports: from riskengine.services import calculate_risk
# Keep this importable from the new path too.
# Usage: from modules.risk_engine.services import calculate_risk
calculate_risk = calculate_risk  # re-export
