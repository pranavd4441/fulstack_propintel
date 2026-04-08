"""
tests/test_property_schema.py

Unit tests for PropertyLookupInput — the shared input schema
that powers all lookup modes.
"""
import pytest
from modules.property.schema import PropertyLookupInput, MODES

BASE = {
    "district": "1", "taluka": "5",
    "village": "23", "property_no": "123/1A",
}


class TestFromParams:
    def test_valid_full_report(self):
        p = PropertyLookupInput.from_params({**BASE, "mode": "full_report"})
        assert p.mode == "full_report"
        assert p.district == "1"

    def test_default_mode_is_full_report(self):
        p = PropertyLookupInput.from_params(BASE)
        assert p.mode == "full_report"

    def test_invalid_mode_raises(self):
        with pytest.raises(ValueError, match="Unknown lookup mode"):
            PropertyLookupInput.from_params({**BASE, "mode": "does_not_exist"})

    def test_missing_district_raises(self):
        bad = {k: v for k, v in BASE.items() if k != "district"}
        bad["mode"] = "712_only"
        with pytest.raises(ValueError, match="district"):
            PropertyLookupInput.from_params(bad)

    def test_igr_year_without_year_raises(self):
        with pytest.raises(ValueError, match="year"):
            PropertyLookupInput.from_params({**BASE, "mode": "igr_year"})

    def test_igr_year_with_year_ok(self):
        p = PropertyLookupInput.from_params({
            **BASE, "mode": "igr_year",
            "extra_params": {"year": 2022}
        })
        assert p.year == 2022

    def test_year_range_defaults(self):
        import datetime
        p = PropertyLookupInput.from_params({**BASE, "mode": "igr_only"})
        assert p.year_start == datetime.date.today().year
        assert p.year_end == p.year_start - 4

    def test_year_range_custom(self):
        p = PropertyLookupInput.from_params({
            **BASE, "mode": "igr_only",
            "extra_params": {"year_start": 2022, "year_end": 2018}
        })
        assert p.year_start == 2022
        assert p.year_end == 2018

    def test_include_risk_override(self):
        # Override: turn risk OFF for full_report
        p = PropertyLookupInput.from_params({
            **BASE, "mode": "full_report",
            "extra_params": {"include_risk": False}
        })
        assert p.should_run_risk() is False

    def test_mode_case_insensitive(self):
        p = PropertyLookupInput.from_params({**BASE, "mode": "FULL_REPORT"})
        assert p.mode == "full_report"


class TestModeFlags:
    def test_712_only_flags(self):
        p = PropertyLookupInput.from_params({**BASE, "mode": "712_only"})
        assert p.should_run_bhulekh() is True
        assert p.should_run_igr()     is False
        assert p.should_run_risk()    is False

    def test_igr_only_flags(self):
        p = PropertyLookupInput.from_params({**BASE, "mode": "igr_only"})
        assert p.should_run_bhulekh() is False
        assert p.should_run_igr()     is True
        assert p.should_run_risk()    is False

    def test_full_report_flags(self):
        p = PropertyLookupInput.from_params({**BASE, "mode": "full_report"})
        assert p.should_run_bhulekh() is True
        assert p.should_run_igr()     is True
        assert p.should_run_risk()    is True

    def test_all_modes_are_in_schema(self):
        for mode in MODES:
            p = PropertyLookupInput.from_params({
                **BASE, "mode": mode,
                "extra_params": {"year": 2022} if mode == "igr_year" else {}
            })
            assert p.mode == mode


class TestParamBuilders:
    def test_bhulekh_params(self):
        p = PropertyLookupInput.from_params({**BASE, "mode": "712_only"})
        bp = p.bhulekh_params()
        assert bp["survey_number"] == "123/1A"
        assert bp["district"] == "1"

    def test_igr_params_year_range(self):
        p = PropertyLookupInput.from_params({
            **BASE, "mode": "igr_only",
            "extra_params": {"year_start": 2022, "year_end": 2019}
        })
        ip = p.igr_params()
        assert ip["year_start"] == 2022
        assert ip["year_end"]   == 2019
        assert ip["property_no"] == "123/1A"

    def test_igr_params_single_year(self):
        p = PropertyLookupInput.from_params({
            **BASE, "mode": "igr_year",
            "extra_params": {"year": 2021}
        })
        ip = p.igr_params()
        assert ip["year_start"] == 2021
        assert ip["year_end"]   == 2021
