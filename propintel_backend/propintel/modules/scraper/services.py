"""
modules/scraper/services.py

Scraper module service layer.

This file has two responsibilities:
1. Register all scraper actions with the dispatcher via @dispatcher.register.
2. Apply any cross-cutting concerns (input sanitisation, audit logging,
   rate limiting) before delegating to the low-level scraper functions.

No Selenium or site-interaction code lives here — that belongs in
bhulekh_scraper.py and igr_scraper.py.

Registered actions
------------------
    scraper.fetch_712           — fetch 7/12 extract (Bhulekh)
    scraper.get_districts       — list all districts from Bhulekh
    scraper.get_talukas         — list talukas for a district
    scraper.get_villages        — list villages for a district + taluka
    scraper.fetch_igr           — fetch IGR registration data
    scraper.search_igr_document — search for a registered document
"""
from __future__ import annotations

import logging

from router.dispatcher import dispatcher
from modules.scraper.bhulekh_scraper import (
    fetch_712 as _fetch_712,
    start_712_session as _start_712_session,
    submit_712_captcha as _submit_712_captcha,
    get_districts as _get_districts,
    get_talukas as _get_talukas,
    get_villages as _get_villages,
)
from modules.scraper.igr_scraper import (
    fetch_igr as _fetch_igr,
    search_igr_document as _search_igr_document,
)

logger = logging.getLogger("propintel.scraper.services")


# ─── Bhulekh (7/12) actions ───────────────────────────────────────────────────

@dispatcher.register("scraper", "fetch_712")
def handle_fetch_712(params: dict) -> dict:
    """
    Legacy alias — starts a 712 session (returns captcha_required).
    Prefer start_712_session + submit_712_captcha for the full flow.
    """
    logger.info(
        "handle_fetch_712: survey=%s village=%s user=%s",
        params.get("survey_number"),
        params.get("village"),
        params.get("_user", {}).get("username"),
    )
    return _fetch_712(params)


@dispatcher.register("scraper", "start_712_session")
def handle_start_712_session(params: dict) -> dict:
    """
    Phase 1 of the Bhulekh two-phase CAPTCHA flow.

    Automates district → taluka → village → survey number entry,
    screenshots the CAPTCHA image, and parks the browser session.

    Returns: { status, session_id, captcha_image_b64, captcha_image_type }
    Required params: district, taluka, village, survey_number
    """
    logger.info(
        "handle_start_712_session: user=%s district=%s survey=%s",
        params.get("_user", {}).get("username"),
        params.get("district"),
        params.get("survey_number"),
    )
    return _start_712_session(params)


@dispatcher.register("scraper", "submit_712_captcha")
def handle_submit_712_captcha(params: dict) -> dict:
    """
    Phase 2 of the Bhulekh two-phase CAPTCHA flow.

    Resumes the parked browser session, fills the human-provided CAPTCHA
    answer, submits the search, and returns the scraped 7/12 extract.

    Returns: { status: "scraped"|"captcha_wrong", raw_extract|captcha_image_b64 }
    Required params: session_id, captcha_answer
    """
    logger.info(
        "handle_submit_712_captcha: session_id=%s user=%s",
        params.get("session_id"),
        params.get("_user", {}).get("username"),
    )
    return _submit_712_captcha(params)


@dispatcher.register("scraper", "get_districts")
def handle_get_districts(params: dict) -> dict:
    """Return all districts available on the Bhulekh portal."""
    logger.info("handle_get_districts called")
    return _get_districts(params)


@dispatcher.register("scraper", "get_talukas")
def handle_get_talukas(params: dict) -> dict:
    """
    Return talukas for a district.
    Required params: district
    """
    logger.info("handle_get_talukas: district=%s", params.get("district"))
    return _get_talukas(params)


@dispatcher.register("scraper", "get_villages")
def handle_get_villages(params: dict) -> dict:
    """
    Return villages for a district + taluka.
    Required params: district, taluka
    """
    logger.info(
        "handle_get_villages: district=%s taluka=%s",
        params.get("district"), params.get("taluka"),
    )
    return _get_villages(params)


# ─── IGR actions ──────────────────────────────────────────────────────────────

@dispatcher.register("scraper", "fetch_igr")
def handle_fetch_igr(params: dict) -> dict:
    """
    Fetch IGR registration data for a property.
    Required params: district, taluka, village
    Optional params: survey_number, year
    """
    logger.info(
        "handle_fetch_igr: district=%s taluka=%s user=%s",
        params.get("district"),
        params.get("taluka"),
        params.get("_user", {}).get("username"),
    )
    return _fetch_igr(params)


@dispatcher.register("scraper", "search_igr_document")
def handle_search_igr_document(params: dict) -> dict:
    """
    Search for a specific registered document.
    Required params: district, document_number, year
    """
    logger.info(
        "handle_search_igr_document: document_number=%s",
        params.get("document_number"),
    )
    return _search_igr_document(params)
