#!/usr/bin/env python
"""
scripts/run_risk_test.py

Quick smoke test for the risk engine without needing a running Django server.
Reads all JSON files in seed_data/ and prints a risk report for each.

Usage: python scripts/run_risk_test.py
"""
import json
import sys
import os

# Ensure project root is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Minimal Django setup (only what the engine needs)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "propintel.settings")

try:
    import django
    django.setup()
except Exception:
    pass  # engine runs without full Django if settings not available

from modules.risk_engine.engine import calculate_risk

SEED_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "seed_data")


def run(file_path: str) -> None:
    with open(file_path, encoding="utf-8") as f:
        data = json.load(f)

    # Strip _comment key (not property data)
    data.pop("_comment", None)

    result = calculate_risk(data)

    print(f"\n{'='*60}")
    print(f"File:              {os.path.basename(file_path)}")
    print(f"Risk Score:        {result['risk_score']}")
    print(f"Risk Level:        {result['risk_level']}")
    print(f"Risk Factors:      {result['risk_factors'] or 'None'}")
    print(f"Recommended Docs:  {result['recommended_documents'] or 'None'}")
    print(f"{'='*60}")


if __name__ == "__main__":
    seed_files = sorted(
        os.path.join(SEED_DIR, f)
        for f in os.listdir(SEED_DIR)
        if f.endswith(".json")
    )

    if not seed_files:
        print(f"No JSON files found in {SEED_DIR}")
        sys.exit(1)

    print(f"Running risk engine on {len(seed_files)} seed file(s)...")
    for fp in seed_files:
        run(fp)
