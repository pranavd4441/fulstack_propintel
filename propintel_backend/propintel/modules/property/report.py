"""
modules/property/report.py

PropertyReport — the unified output structure for all lookup modes.

build_report() is called by the orchestrator once all data is collected.
It assembles only the sections that belong to the requested mode and
marks unavailable sections clearly so the frontend can render them
conditionally.
"""
from __future__ import annotations

import datetime
from dataclasses import dataclass, field
from typing import Optional

from modules.property.schema import PropertyLookupInput


@dataclass
class PropertyReport:
    """
    The structured result of a property lookup.

    Sections that were not requested (based on mode) are None.
    Sections that were requested but failed contain an "error" key.
    """
    # Identity
    lookup_mode:    str
    generated_at:   str = field(default_factory=lambda: datetime.datetime.utcnow().isoformat())

    # Location echo
    location: dict = field(default_factory=dict)

    # Results — None means "not requested", {} means "requested but empty"
    bhulekh_extract: Optional[dict] = None   # raw 7/12 text + status
    igr_history:     Optional[dict] = None   # results_by_year + totals
    risk_assessment: Optional[dict] = None   # risk_score, risk_level, etc.

    def to_dict(self) -> dict:
        d = {
            "lookup_mode":  self.lookup_mode,
            "generated_at": self.generated_at,
            "location":     self.location,
        }
        # Only include sections that were requested
        if self.bhulekh_extract is not None:
            d["bhulekh_extract"] = self.bhulekh_extract
        if self.igr_history is not None:
            d["igr_history"] = self.igr_history
        if self.risk_assessment is not None:
            d["risk_assessment"] = self.risk_assessment
        return d


def build_report(
    lookup:      PropertyLookupInput,
    bhulekh:     Optional[dict],
    igr_result:  Optional[dict],
    risk_result: Optional[dict],
) -> PropertyReport:
    """
    Assemble a PropertyReport from raw scraper outputs.
    """
    report = PropertyReport(lookup_mode=lookup.mode)

    # ── Location ──────────────────────────────────────────────────────────────
    report.location = {
        "district":    lookup.district,
        "taluka":      lookup.taluka,
        "village":     lookup.village,
        "property_no": lookup.property_no,
    }
    # Enrich with human-readable names from Bhulekh if available
    if bhulekh and bhulekh.get("selected_inputs"):
        si = bhulekh["selected_inputs"]
        report.location.update({
            "district_name": si.get("district_name", ""),
            "taluka_name":   si.get("taluka_name", ""),
            "village_name":  si.get("village_name", ""),
            "survey_number": si.get("survey_number", lookup.property_no),
        })

    # ── Bhulekh 7/12 extract ──────────────────────────────────────────────────
    if lookup.should_run_bhulekh():
        if bhulekh is None:
            report.bhulekh_extract = {"status": "not_run", "data": None}
        elif bhulekh.get("error"):
            report.bhulekh_extract = {"status": "error", "error": bhulekh["error"]}
        elif bhulekh.get("status") == "scraped":
            report.bhulekh_extract = {
                "status": "success",
                "data":   bhulekh.get("raw_extract"),
            }
        else:
            report.bhulekh_extract = {
                "status": bhulekh.get("status", "unknown"),
                "data":   None,
            }

    # ── IGR transaction history ───────────────────────────────────────────────
    if lookup.should_run_igr():
        if igr_result is None:
            report.igr_history = {"status": "not_run", "data": None}
        elif igr_result.get("error"):
            report.igr_history = {"status": "error", "error": igr_result["error"]}
        else:
            report.igr_history = {
                "status":          "success",
                "years_searched":  igr_result.get("years_searched", []),
                "total_records":   igr_result.get("total_records", 0),
                "results_by_year": igr_result.get("results_by_year", {}),
                "failed_years":    igr_result.get("failed_years", []),
                "no_data_years":   igr_result.get("no_data_years", []),
            }

    # ── Risk assessment ───────────────────────────────────────────────────────
    if lookup.should_run_risk():
        if risk_result is None:
            report.risk_assessment = {"status": "not_run"}
        elif risk_result.get("error"):
            report.risk_assessment = {"status": "error", "error": risk_result["error"]}
        else:
            report.risk_assessment = {
                "status":                "success",
                "risk_score":            risk_result.get("risk_score"),
                "risk_level":            risk_result.get("risk_level"),
                "risk_factors":          risk_result.get("risk_factors", []),
                "recommended_documents": risk_result.get("recommended_documents", []),
                "findings":              risk_result.get("findings", []),
            }

    return report
