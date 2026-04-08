"""
modules/property/schema.py

Shared input/output schema for all property lookup modes.

LOOKUP MODES
────────────
Every UI button — wherever it lives on the frontend — maps to exactly
one mode string.  The orchestrator reads the mode and decides which
scrapers and engines to run.

    Mode string          What runs
    ─────────────────────────────────────────────────────────────────
    "712_only"           Bhulekh 7/12 scraper only
    "igr_only"           IGR scraper only (requires year_start/year_end)
    "igr_year"           IGR scraper, single year (requires year)
    "full_report"        Bhulekh + IGR + risk engine
    "712_and_risk"       Bhulekh + risk engine (no IGR)
    "igr_and_risk"       IGR + risk engine (no Bhulekh)

SHARED INPUT FIELDS
───────────────────
All modes share the same base location fields.
Extra mode-specific fields live in `extra_params`.

    district     str   — district code from Bhulekh/IGR dropdown
    taluka       str   — taluka code
    village      str   — village code (Bhulekh) or name/code (IGR)
    property_no  str   — survey number (Bhulekh) / property number (IGR)
    mode         str   — one of the mode strings above

    extra_params dict  — mode-specific overrides:
        year_start   int  — IGR year range start  (default: current year)
        year_end     int  — IGR year range end     (default: year_start - 4)
        year         int  — IGR single year        (for "igr_year" mode)
        include_risk bool — override risk engine inclusion
"""
from __future__ import annotations

import datetime
from dataclasses import dataclass, field
from typing import Optional

# ── Valid modes ───────────────────────────────────────────────────────────────

MODES = {
    "712_only":      {"bhulekh": True,  "igr": False, "risk": False},
    "igr_only":      {"bhulekh": False, "igr": True,  "risk": False},
    "igr_year":      {"bhulekh": False, "igr": True,  "risk": False},
    "full_report":   {"bhulekh": True,  "igr": True,  "risk": True},
    "712_and_risk":  {"bhulekh": True,  "igr": False, "risk": True},
    "igr_and_risk":  {"bhulekh": False, "igr": True,  "risk": True},
}

DEFAULT_MODE = "full_report"


# ── Input schema ──────────────────────────────────────────────────────────────

@dataclass
class PropertyLookupInput:
    """
    Normalised, validated input for any property lookup mode.
    Build via PropertyLookupInput.from_params(params_dict).
    """
    district:    str
    taluka:      str
    village:     str
    property_no: str
    mode:        str
    district_name: str = ""
    taluka_name: str = ""
    village_name: str = ""

    # IGR year range (resolved from extra_params)
    year_start:  int = field(default_factory=lambda: datetime.date.today().year)
    year_end:    int = 0          # set in __post_init__
    year:        Optional[int] = None   # single-year override for "igr_year"

    # Risk engine override
    include_risk: Optional[bool] = None   # None = follow MODES table

    def __post_init__(self):
        if self.year_end == 0:
            self.year_end = self.year_start - 4

    @classmethod
    def from_params(cls, params: dict) -> "PropertyLookupInput":
        """
        Build and validate a PropertyLookupInput from a raw params dict.
        Raises ValueError with a clear message if required fields are missing.
        """
        required = ["district", "taluka", "village", "property_no"]
        missing = [f for f in required if not str(params.get(f, "")).strip()]
        if missing:
            raise ValueError(f"Missing required property lookup fields: {missing}")

        mode = str(params.get("mode", DEFAULT_MODE)).strip().lower()
        if mode not in MODES:
            raise ValueError(
                f"Unknown lookup mode '{mode}'. "
                f"Valid modes: {list(MODES.keys())}"
            )

        extra = params.get("extra_params", {}) or {}
        current_year = datetime.date.today().year

        year_start = int(extra.get("year_start", current_year))
        year_end   = int(extra.get("year_end",   year_start - 4))
        year       = int(extra["year"]) if extra.get("year") else None

        # For igr_year mode, year is mandatory
        if mode == "igr_year" and year is None:
            raise ValueError("Mode 'igr_year' requires extra_params.year")

        include_risk = extra.get("include_risk")
        if include_risk is not None:
            include_risk = bool(include_risk)

        return cls(
            district     = str(params["district"]).strip(),
            taluka       = str(params["taluka"]).strip(),
            village      = str(params["village"]).strip(),
            property_no  = str(params["property_no"]).strip(),
            mode         = mode,
            district_name = str(params.get("district_name", "")).strip(),
            taluka_name   = str(params.get("taluka_name", "")).strip(),
            village_name  = str(params.get("village_name", "")).strip(),
            year_start   = year_start,
            year_end     = year_end,
            year         = year,
            include_risk = include_risk,
        )

    def should_run_bhulekh(self) -> bool:
        return MODES[self.mode]["bhulekh"]

    def should_run_igr(self) -> bool:
        return MODES[self.mode]["igr"]

    def should_run_risk(self) -> bool:
        if self.include_risk is not None:
            return self.include_risk
        return MODES[self.mode]["risk"]

    def igr_params(self) -> dict:
        """Build the params dict for the IGR scraper."""
        base = {
            "district":    self.district,
            "taluka":      self.taluka,
            "village":     self.village_name or self.village,
            "property_no": self.property_no,
        }
        if self.mode == "igr_year" and self.year:
            base["year_start"] = self.year
            base["year_end"]   = self.year
        else:
            base["year_start"] = self.year_start
            base["year_end"]   = self.year_end
        return base

    def bhulekh_params(self) -> dict:
        """Build the params dict for the Bhulekh scraper."""
        return {
            "district":      self.district,
            "taluka":        self.taluka,
            "village":       self.village,
            "survey_number": self.property_no,
        }
