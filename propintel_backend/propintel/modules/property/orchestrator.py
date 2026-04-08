"""
modules/property/orchestrator.py

Property Lookup Orchestrator.

The single function `run_lookup(input)` is the brain that:

1. Reads the mode from PropertyLookupInput
2. Decides which scrapers / engines to call
3. Runs them (Bhulekh is two-phase, IGR is single-call)
4. Passes scraper results into the risk engine when needed
5. Returns a merged, structured PropertyReport

CONCURRENCY NOTE
────────────────
Bhulekh requires human CAPTCHA interaction between phase 1 and phase 2,
so it cannot run truly in parallel with IGR.  The orchestrator runs IGR
first (it's fully automatic) while the CAPTCHA challenge is being shown
to the user.

For "full_report" and "igr_and_risk" modes:
  - IGR runs first (automatic, returns data synchronously)
  - Bhulekh phase 1 starts → returns captcha_required to the client
  - Client shows CAPTCHA, user fills it
  - Client calls submit_712_captcha → Bhulekh completes
  - Risk engine runs on combined data

This is handled by separating the orchestrator into two callable steps:
  - start_lookup()   → starts IGR + Bhulekh phase 1, returns CAPTCHA challenge
  - resume_lookup()  → completes Bhulekh phase 2, runs risk, builds report
"""
from __future__ import annotations

import logging
from typing import Optional

from core.exceptions import ScraperError
from modules.property.schema import PropertyLookupInput
from modules.property.report import PropertyReport, build_report

logger = logging.getLogger("propintel.property.orchestrator")


def start_lookup(lookup: PropertyLookupInput, user_meta: dict) -> dict:
    """
    Start a property lookup.

    - If Bhulekh is needed: runs IGR (if needed) then starts Bhulekh
      phase 1 and returns a captcha_required response.
    - If only IGR is needed: runs IGR synchronously and returns the full
      report immediately.
    - If only risk engine is needed (unusual): runs it on the supplied data.

    Returns a dict with status "captcha_required" or "complete".
    """
    logger.info(
        "start_lookup: mode=%s district=%s taluka=%s village=%s property_no=%s user=%s",
        lookup.mode, lookup.district, lookup.taluka,
        lookup.village, lookup.property_no,
        user_meta.get("username"),
    )

    igr_result  = None
    bhulekh_session_id = None
    bhulekh_captcha_b64 = None
    bhulekh_captcha_type = None

    # ── Step 1: Run IGR (fully automatic, no CAPTCHA) ─────────────────────────
    if lookup.should_run_igr():
        logger.info("start_lookup: running IGR scraper")
        try:
            from modules.scraper.igr_scraper import fetch_igr
            igr_result = fetch_igr(lookup.igr_params())
            logger.info(
                "IGR complete: total_records=%s failed_years=%s",
                igr_result.get("total_records"),
                igr_result.get("failed_years"),
            )
        except ScraperError as exc:
            logger.warning("IGR scraper failed: %s", exc)
            igr_result = {"error": str(exc), "total_records": 0, "results_by_year": {}}
        except Exception as exc:
            logger.exception("IGR unexpected error: %s", exc)
            igr_result = {"error": str(exc), "total_records": 0, "results_by_year": {}}

    # ── Step 2: Start Bhulekh (returns CAPTCHA challenge) ─────────────────────
    if lookup.should_run_bhulekh():
        logger.info("start_lookup: starting Bhulekh phase 1")
        try:
            from modules.scraper.bhulekh_scraper import start_712_session
            b_result = start_712_session(lookup.bhulekh_params())

            if b_result.get("status") == "captcha_required":
                bhulekh_session_id   = b_result["session_id"]
                bhulekh_captcha_b64  = b_result["captcha_image_b64"]
                bhulekh_captcha_type = b_result.get("captcha_image_type", "image/png")

                # Return intermediate response — client must submit CAPTCHA
                return {
                    "status":              "captcha_required",
                    "session_id":          bhulekh_session_id,
                    "captcha_image_b64":   bhulekh_captcha_b64,
                    "captcha_image_type":  bhulekh_captcha_type,
                    "message":             "Please solve the CAPTCHA to continue.",
                    # Include IGR data so the client can start showing it
                    "igr_result":          igr_result,
                    "lookup_mode":         lookup.mode,
                    # Echo inputs so client can pass them to resume_lookup
                    "lookup_inputs": {
                        "district":    lookup.district,
                        "taluka":      lookup.taluka,
                        "village":     lookup.village,
                        "property_no": lookup.property_no,
                        "mode":        lookup.mode,
                    },
                }

            elif b_result.get("status") == "scraped":
                # Rare: no CAPTCHA on this page — Bhulekh already done
                return _finish_lookup(
                    lookup     = lookup,
                    bhulekh    = b_result,
                    igr_result = igr_result,
                )

        except ScraperError as exc:
            logger.warning("Bhulekh phase 1 failed: %s", exc)
            # Bhulekh failed — if IGR ran, still return it
            if igr_result is not None:
                return _finish_lookup(
                    lookup     = lookup,
                    bhulekh    = {"error": str(exc), "status": "failed"},
                    igr_result = igr_result,
                )
            raise

    # ── IGR-only or risk-only path: complete immediately ──────────────────────
    return _finish_lookup(
        lookup     = lookup,
        bhulekh    = None,
        igr_result = igr_result,
    )


def resume_lookup(
    lookup:         PropertyLookupInput,
    session_id:     str,
    captcha_answer: str,
    igr_result:     Optional[dict],
    user_meta:      dict,
) -> dict:
    """
    Resume a lookup after the user has solved the Bhulekh CAPTCHA.

    Called when the client posts back with:
      { "session_id": "...", "captcha_answer": "X7K9", "igr_result": {...} }

    Completes Bhulekh phase 2, then runs the risk engine (if needed),
    and builds the final report.
    """
    logger.info(
        "resume_lookup: session_id=%s mode=%s user=%s",
        session_id, lookup.mode, user_meta.get("username"),
    )

    from modules.scraper.bhulekh_scraper import submit_712_captcha
    b_result = submit_712_captcha({
        "session_id":     session_id,
        "captcha_answer": captcha_answer,
    })

    if b_result.get("status") == "captcha_wrong":
        # Pass the new CAPTCHA image back for another attempt
        return {
            "status":             "captcha_wrong",
            "session_id":         b_result["session_id"],
            "captcha_image_b64":  b_result["captcha_image_b64"],
            "captcha_image_type": b_result.get("captcha_image_type", "image/png"),
            "message":            b_result.get("message", "Wrong CAPTCHA, please try again."),
            "attempts_remaining": b_result.get("attempts_remaining", 4),
            "igr_result":         igr_result,
        }

    # CAPTCHA accepted — build the final report
    return _finish_lookup(
        lookup     = lookup,
        bhulekh    = b_result,
        igr_result = igr_result,
    )


def _finish_lookup(
    lookup:     PropertyLookupInput,
    bhulekh:    Optional[dict],
    igr_result: Optional[dict],
) -> dict:
    """
    Run the risk engine (if needed) and assemble the final report.
    """
    risk_result = None

    if lookup.should_run_risk():
        logger.info("_finish_lookup: running risk engine")
        try:
            risk_data = _build_risk_input(bhulekh, igr_result)
            from modules.risk_engine.engine import calculate_risk
            risk_result = calculate_risk(risk_data)
            logger.info(
                "Risk engine: score=%s level=%s",
                risk_result.get("risk_score"),
                risk_result.get("risk_level"),
            )
        except Exception as exc:
            logger.exception("Risk engine failed: %s", exc)
            risk_result = {"error": str(exc)}

    report = build_report(
        lookup     = lookup,
        bhulekh    = bhulekh,
        igr_result = igr_result,
        risk_result = risk_result,
    )

    return {
        "status":  "complete",
        "report":  report.to_dict(),
    }


def _build_risk_input(bhulekh: Optional[dict], igr_result: Optional[dict]) -> dict:
    """
    Merge Bhulekh and IGR data into the flat dict the risk engine expects.
    """
    data: dict = {}

    # From Bhulekh 7/12
    if bhulekh and bhulekh.get("status") == "scraped":
        extract = bhulekh.get("raw_extract", {})
        raw_text = extract.get("text", "") if isinstance(extract, dict) else ""
        # TODO: parse raw_text into structured fields when a parser is built
        # For now pass the raw text; rules that need structured data will skip
        data["raw_712_text"] = raw_text

        inputs = bhulekh.get("selected_inputs", {})
        data["district_name"] = inputs.get("district_name", "")
        data["taluka_name"]   = inputs.get("taluka_name", "")
        data["village_name"]  = inputs.get("village_name", "")
        data["survey_number"] = inputs.get("survey_number", "")

    # From IGR
    if igr_result and not igr_result.get("error"):
        total = igr_result.get("total_records", 0)
        data["igr_record_available"] = total > 0
        data["igr_total_records"]    = total

        # Flatten all records into a list
        all_records = []
        for year_records in igr_result.get("results_by_year", {}).values():
            all_records.extend(year_records)
        data["igr_records"] = all_records

        # Derive risk-engine fields from IGR data
        if all_records:
            sellers    = {r["seller_name"]    for r in all_records if r.get("seller_name")}
            purchasers = {r["purchaser_name"] for r in all_records if r.get("purchaser_name")}
            data["owners"] = list(purchasers)
            if len(sellers | purchasers) > 1:
                data["multiple_parties"] = True

    return data
