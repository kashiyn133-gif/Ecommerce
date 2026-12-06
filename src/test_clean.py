"""
test_clean.py - M2 Data Quality Analyst
=======================================
Quick checks that data/interim/orders_clean.csv is correct after cleaning.

How to run (from the project root, with .venv active):
    python src/clean.py
    python src/test_clean.py
"""

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CLEAN_FILE = ROOT / "data" / "interim" / "orders_clean.csv"
RAW_ORDERS = ROOT / "data" / "raw" / "olist_orders_dataset.csv"

# Flags that count as data errors (same list as QUALITY_ISSUE_RULES in clean.py)
QUALITY_FLAGS = [
    "flag_delivered_no_delivery_date",   # DQ-01
    "flag_canceled_with_delivery_date",  # DQ-02
    "flag_delivered_no_carrier_date",    # DQ-03
    "flag_delivered_no_approval_date",   # DQ-04
    "flag_carrier_before_purchase",      # DQ-05
    "flag_carrier_before_approval",      # DQ-06
    "flag_delivered_before_carrier",     # DQ-07
    "flag_no_items",                     # DQ-09
]


def main():
    if not CLEAN_FILE.exists():
        sys.exit("STOPPED: data/interim/orders_clean.csv not found. Run `python src/clean.py` first.")

    df = pd.read_csv(CLEAN_FILE)
    raw = pd.read_csv(RAW_ORDERS, usecols=["order_id"])
    flag_cols = [c for c in df.columns if c.startswith("flag_")]

    checks = [
        ("Same number of rows as the raw orders file",
         len(df) == len(raw)),
        ("order_id is unique (one row per order)",
         df["order_id"].is_unique),
        ("Exactly the same order_ids as the raw file",
         set(df["order_id"]) == set(raw["order_id"])),
        ("Every flag column contains only True/False",
         all(df[c].isin([True, False]).all() for c in flag_cols)),
        ("flag_any_quality_issue = any of DQ-01 to DQ-07, DQ-09",
         (df["flag_any_quality_issue"] == df[QUALITY_FLAGS].any(axis=1)).all()),
        ("flag_no_items is True exactly when item_count = 0",
         (df["flag_no_items"] == (df["item_count"] == 0)).all()),
        ("flag_multiple_reviews is True exactly when review_count > 1",
         (df["flag_multiple_reviews"] == (df["review_count"] > 1)).all()),
        ("review_score_latest is between 1 and 5 when present",
         df["review_score_latest"].dropna().between(1, 5).all()),
        ("review_score_latest is empty exactly when review_count = 0",
         (df["review_score_latest"].isna() == (df["review_count"] == 0)).all()),
    ]

    for name, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")

    failed = [name for name, ok in checks if not ok]
    if failed:
        sys.exit(f"\n{len(failed)} check(s) failed.")
    print(f"\nAll {len(checks)} checks passed on {len(df):,} orders.")


if __name__ == "__main__":
    main()