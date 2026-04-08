"""
modules/property/services.py

Property module — unified lookup service.

Registered actions
──────────────────
    property.lookup         — start a property lookup (phase 1)
    property.submit_captcha — resume after CAPTCHA solve (phase 2)
    property.modes          — return all valid modes + their descriptions

FRONTEND INTEGRATION
─────────────────────
Every button in the UI — wherever it lives — calls the same two endpoints:

  1. POST /api/v1/process/
       { "module": "property",
         "action": "lookup",
         "params": {
             "district":    "1",
             "taluka":      "5",
             "village":     "23",
             "property_no": "123/1A",
             "mode":        "full_report",          ← set by the button
             "extra_params": {
                 "year_start": 2024,                ← IGR modes only
                 "year_end":   2020
             }
         }
       }

     Response is either:
       { "status": "captcha_required", "session_id": "...", "captcha_image_b64": "..." }
     or:
       { "status": "complete", "report": { ... } }

  2. POST /api/v1/process/   (only if step 1 returned captcha_required)
       { "module": "property",
         "action": "submit_captcha",
         "params": {
             "session_id":     "abc123",
             "captcha_answer": "X7K9",
             "igr_result":     { ... },   ← echo back from step 1 response
             "mode":           "full_report",
             "district": "1", "taluka": "5", "village": "23", "property_no": "123/1A"
         }
       }

     Response is either:
       { "status": "captcha_wrong", "captcha_image_b64": "..." }   ← try again
     or:
       { "status": "complete", "report": { ... } }                 ← done
"""
from __future__ import annotations

import logging

from router.dispatcher import dispatcher
from modules.property.schema import PropertyLookupInput, MODES
from modules.property.orchestrator import start_lookup, resume_lookup

logger = logging.getLogger("propintel.property.services")


@dispatcher.register("property", "lookup")
def handle_lookup(params: dict) -> dict:
    """
    Start a property lookup.

    Reads the `mode` field to determine which scrapers to run.
    If Bhulekh is included, returns captcha_required.
    If IGR-only or risk-only, returns the complete report immediately.

    Required params: district, taluka, village, property_no, mode
    Optional params: extra_params { year_start, year_end, year, include_risk }
    """
    user_meta = params.get("_user", {})

    try:
        lookup = PropertyLookupInput.from_params(params)
    except ValueError as exc:
        from core.exceptions import PropIntelBaseException
        raise PropIntelBaseException(str(exc)) from exc

    logger.info(
        "handle_lookup: mode=%s user=%s district=%s property_no=%s",
        lookup.mode, user_meta.get("username"),
        lookup.district, lookup.property_no,
    )

    return start_lookup(lookup=lookup, user_meta=user_meta)


@dispatcher.register("property", "submit_captcha")
def handle_submit_captcha(params: dict) -> dict:
    """
    Resume a property lookup after the user has solved the Bhulekh CAPTCHA.

    Required params:
        session_id      — from the captcha_required response
        captcha_answer  — what the user typed
        mode            — same mode as the original lookup call
        district, taluka, village, property_no — same as original
        igr_result      — echo back the igr_result from the captcha_required response
    """
    user_meta = params.get("_user", {})

    session_id     = str(params.get("session_id", "")).strip()
    captcha_answer = str(params.get("captcha_answer", "")).strip()
    igr_result     = params.get("igr_result")   # may be None for 712_only mode

    if not session_id or not captcha_answer:
        from core.exceptions import PropIntelBaseException
        raise PropIntelBaseException("session_id and captcha_answer are required.")

    try:
        lookup = PropertyLookupInput.from_params(params)
    except ValueError as exc:
        from core.exceptions import PropIntelBaseException
        raise PropIntelBaseException(str(exc)) from exc

    logger.info(
        "handle_submit_captcha: session_id=%s user=%s mode=%s",
        session_id, user_meta.get("username"), lookup.mode,
    )

    return resume_lookup(
        lookup         = lookup,
        session_id     = session_id,
        captcha_answer = captcha_answer,
        igr_result     = igr_result,
        user_meta      = user_meta,
    )


@dispatcher.register("property", "modes")
def handle_modes(params: dict) -> dict:
    """
    Return all valid lookup modes with descriptions.
    Useful for the frontend to render mode-selection UI dynamically.
    """
    descriptions = {
        "712_only":     "7/12 land extract only (Bhulekh)",
        "igr_only":     "IGR transaction history only (year range)",
        "igr_year":     "IGR transaction history for a single year",
        "full_report":  "Full property report: 7/12 + IGR + risk assessment",
        "712_and_risk": "7/12 extract + risk assessment",
        "igr_and_risk": "IGR history + risk assessment",
    }
    return {
        "modes": [
            {
                "mode":         mode,
                "description":  descriptions.get(mode, ""),
                "runs_bhulekh": flags["bhulekh"],
                "runs_igr":     flags["igr"],
                "runs_risk":    flags["risk"],
            }
            for mode, flags in MODES.items()
        ]
    }
