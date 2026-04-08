"""
modules/risk_engine/engine.py

Core risk scoring engine for PropIntel.

Takes structured land/property data (from the scraper module or directly
from the client) and returns a risk score, risk level, flagged factors,
and a list of recommended documents to verify.

Design principles
-----------------
- Pure Python functions. No I/O, no Django, no Selenium.
- Each rule is a self-contained function that returns a RuleFinding.
- The engine aggregates findings and computes the final score.
- Adding a new rule = writing a new function + adding it to RULE_REGISTRY.

Risk levels
-----------
    0–30    LOW
    31–60   MEDIUM
    61–85   HIGH
    86–100  CRITICAL
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field

logger = logging.getLogger("propintel.risk_engine")


# ─── Data structures ──────────────────────────────────────────────────────────

@dataclass
class RuleFinding:
    """Result of a single rule evaluation."""
    rule_id:     str
    description: str
    weight:      int          # contribution to the risk score (0–100)
    triggered:   bool         # True = risk factor present
    detail:      str = ""     # human-readable explanation


@dataclass
class RiskReport:
    """Aggregated output of the risk engine."""
    risk_score:           int
    risk_level:           str
    risk_factors:         list[str]      = field(default_factory=list)
    recommended_documents: list[str]     = field(default_factory=list)
    findings:             list[dict]     = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "risk_score":             self.risk_score,
            "risk_level":             self.risk_level,
            "risk_factors":           self.risk_factors,
            "recommended_documents":  self.recommended_documents,
            "findings":               self.findings,
        }


# ─── Individual rules ─────────────────────────────────────────────────────────
# Each rule function receives the full data dict and returns a RuleFinding.

def rule_missing_owner_name(data: dict) -> RuleFinding:
    name = data.get("owner_name", "").strip()
    triggered = not bool(name)
    return RuleFinding(
        rule_id="MISSING_OWNER_NAME",
        description="Owner name is absent",
        weight=20,
        triggered=triggered,
        detail="Owner name not found in land record." if triggered else "",
    )


def rule_encumbrance_present(data: dict) -> RuleFinding:
    encumbrance = data.get("encumbrance", False)
    triggered = bool(encumbrance)
    return RuleFinding(
        rule_id="ENCUMBRANCE_PRESENT",
        description="Property has an encumbrance / charge",
        weight=30,
        triggered=triggered,
        detail="Encumbrance flag is set on this property." if triggered else "",
    )


def rule_multiple_owners(data: dict) -> RuleFinding:
    owners = data.get("owners", [])
    triggered = isinstance(owners, list) and len(owners) > 1
    return RuleFinding(
        rule_id="MULTIPLE_OWNERS",
        description="Multiple owners listed",
        weight=15,
        triggered=triggered,
        detail=f"{len(owners)} owners found — consent of all may be required." if triggered else "",
    )


def rule_area_mismatch(data: dict) -> RuleFinding:
    """Flag if the stated area deviates significantly from the registered area."""
    stated   = data.get("stated_area_sqft")
    recorded = data.get("recorded_area_sqft")
    if stated is None or recorded is None:
        return RuleFinding(
            rule_id="AREA_MISMATCH",
            description="Area mismatch between stated and registered figures",
            weight=25,
            triggered=False,
            detail="Insufficient data to compare areas.",
        )
    try:
        stated, recorded = float(stated), float(recorded)
        if recorded == 0:
            raise ZeroDivisionError
        pct_diff = abs(stated - recorded) / recorded * 100
        triggered = pct_diff > 10          # flag if >10% discrepancy
    except (ValueError, ZeroDivisionError):
        triggered = False
        pct_diff  = 0

    return RuleFinding(
        rule_id="AREA_MISMATCH",
        description="Area mismatch between stated and registered figures",
        weight=25,
        triggered=triggered,
        detail=f"Area differs by {pct_diff:.1f}% (stated={stated}, recorded={recorded})." if triggered else "",
    )


def rule_pending_litigation(data: dict) -> RuleFinding:
    litigation = data.get("litigation_pending", False)
    triggered  = bool(litigation)
    return RuleFinding(
        rule_id="PENDING_LITIGATION",
        description="Pending litigation on property",
        weight=40,
        triggered=triggered,
        detail="Active court case or dispute noted on record." if triggered else "",
    )


def rule_recent_transfer(data: dict) -> RuleFinding:
    """Flag if the property was transferred very recently (within 6 months)."""
    months_since_transfer = data.get("months_since_last_transfer")
    if months_since_transfer is None:
        return RuleFinding(
            rule_id="RECENT_TRANSFER",
            description="Very recent ownership transfer",
            weight=20,
            triggered=False,
            detail="Transfer date not available.",
        )
    try:
        months = float(months_since_transfer)
        triggered = months < 6
    except (ValueError, TypeError):
        triggered = False

    return RuleFinding(
        rule_id="RECENT_TRANSFER",
        description="Very recent ownership transfer",
        weight=20,
        triggered=triggered,
        detail=f"Property transferred {months_since_transfer} month(s) ago." if triggered else "",
    )


def rule_no_igr_record(data: dict) -> RuleFinding:
    igr_available = data.get("igr_record_available", True)
    triggered = not bool(igr_available)
    return RuleFinding(
        rule_id="NO_IGR_RECORD",
        description="No IGR registration record found",
        weight=35,
        triggered=triggered,
        detail="Property could not be traced in IGR records." if triggered else "",
    )


def rule_government_acquisition(data: dict) -> RuleFinding:
    govt = data.get("government_acquisition", False)
    triggered = bool(govt)
    return RuleFinding(
        rule_id="GOVT_ACQUISITION",
        description="Government acquisition / reservation noted",
        weight=50,
        triggered=triggered,
        detail="Property is under government acquisition or reservation." if triggered else "",
    )


# ─── Rule registry ────────────────────────────────────────────────────────────
# Add new rules here. Order doesn't affect scoring.

RULE_REGISTRY = [
    rule_missing_owner_name,
    rule_encumbrance_present,
    rule_multiple_owners,
    rule_area_mismatch,
    rule_pending_litigation,
    rule_recent_transfer,
    rule_no_igr_record,
    rule_government_acquisition,
]

# Documents recommended when specific rules fire
_RULE_DOCUMENT_MAP: dict[str, list[str]] = {
    "MISSING_OWNER_NAME":    ["7/12 extract", "Property card"],
    "ENCUMBRANCE_PRESENT":   ["Encumbrance certificate", "Bank NOC"],
    "MULTIPLE_OWNERS":       ["All owners' consent letters", "Heirship certificate"],
    "AREA_MISMATCH":         ["Survey report", "Physical inspection report"],
    "PENDING_LITIGATION":    ["Court stay order", "Advocate search report"],
    "RECENT_TRANSFER":       ["Sale deed", "Previous chain of title documents"],
    "NO_IGR_RECORD":         ["IGR document search report", "Sale agreement"],
    "GOVT_ACQUISITION":      ["Government gazette notification", "Acquisition order"],
}


# ─── Scoring engine ───────────────────────────────────────────────────────────

def calculate_risk(data: dict) -> dict:
    """
    Run all rules against `data` and return a RiskReport dict.

    Parameters
    ----------
    data : dict — structured property/land data.  Keys are documented
                  per-rule above.  Unknown keys are silently ignored.

    Returns
    -------
    dict — RiskReport.to_dict()
    """
    logger.info("calculate_risk: running %d rules", len(RULE_REGISTRY))

    findings: list[RuleFinding] = []
    for rule_fn in RULE_REGISTRY:
        try:
            finding = rule_fn(data)
            findings.append(finding)
        except Exception as exc:
            logger.warning("Rule %s raised an error: %s", rule_fn.__name__, exc)

    # Weighted score: sum of weights of triggered rules, capped at 100
    total_weight   = sum(f.weight for f in findings)
    triggered_weight = sum(f.weight for f in findings if f.triggered)

    if total_weight == 0:
        risk_score = 0
    else:
        risk_score = min(100, round((triggered_weight / total_weight) * 100))

    risk_level = _score_to_level(risk_score)

    triggered_findings = [f for f in findings if f.triggered]
    risk_factors       = [f.description for f in triggered_findings]

    # Collect recommended documents (de-duplicated, preserving order)
    seen_docs: set[str] = set()
    recommended_documents: list[str] = []
    for f in triggered_findings:
        for doc in _RULE_DOCUMENT_MAP.get(f.rule_id, []):
            if doc not in seen_docs:
                recommended_documents.append(doc)
                seen_docs.add(doc)

    report = RiskReport(
        risk_score=risk_score,
        risk_level=risk_level,
        risk_factors=risk_factors,
        recommended_documents=recommended_documents,
        findings=[
            {
                "rule_id":     f.rule_id,
                "description": f.description,
                "triggered":   f.triggered,
                "weight":      f.weight,
                "detail":      f.detail,
            }
            for f in findings
        ],
    )

    logger.info(
        "calculate_risk complete: score=%d level=%s factors=%d",
        risk_score, risk_level, len(risk_factors),
    )
    return report.to_dict()


def _score_to_level(score: int) -> str:
    if score <= 30:
        return "LOW"
    if score <= 60:
        return "MEDIUM"
    if score <= 85:
        return "HIGH"
    return "CRITICAL"
