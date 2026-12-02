import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))   # agar kpi.py root mein hai to: sys.path.insert(0, str(ROOT))
import kpi

# order_status, purchase, carrier, delivered_customer, estimated
OK = ("delivered", "2018-01-01", "2018-01-02", "2018-01-05", "2018-01-10")

def make_orders(rows):
    cols = ["order_id", "order_status", "order_purchase_timestamp",
            "order_delivered_carrier_date", "order_delivered_customer_date",
            "order_estimated_delivery_date"]
    df = pd.DataFrame(rows, columns=cols)
    for c in cols[2:]:
        df[c] = pd.to_datetime(
            pd.Series([pd.NaT if x is None else pd.Timestamp(x) for x in df[c]],
                      index=df.index))
    return df


# ---- missing timestamps ----
def test_missing_purchase_excluded():
    df = make_orders([("a", *OK),
                      ("b", "delivered", None, "2018-01-02", "2018-01-05", "2018-01-10")])
    d, p = kpi.avg_delivery_duration(df), kpi.avg_processing_time(df)
    assert d.denominator == 1 and d.value == pytest.approx(4.0)
    assert p.denominator == 1 and p.value == pytest.approx(1.0)
    assert d.exclusion_reasons["delivered but no purchase timestamp"] == 1


def test_missing_carrier_excluded_from_processing_only():
    df = make_orders([("a", *OK),
                      ("b", "delivered", "2018-01-01", None, "2018-01-05", "2018-01-10")])
    p, d = kpi.avg_processing_time(df), kpi.avg_delivery_duration(df)
    assert p.denominator == 1 and d.denominator == 2
    assert p.exclusion_reasons["delivered but no carrier date (DQ-03)"] == 1


def test_missing_delivery_date_excluded():
    df = make_orders([("a", *OK),
                      ("b", "delivered", "2018-01-01", "2018-01-02", None, "2018-01-10")])
    d = kpi.avg_delivery_duration(df)
    assert d.denominator == 1
    assert d.exclusion_reasons["delivered but no delivery date (DQ-01)"] == 1


def test_non_delivered_orders_are_excluded():
    df = make_orders([("a", *OK),
                      ("b", "shipped", "2018-01-01", "2018-01-02", "2018-01-05", "2018-01-10")])
    assert kpi.avg_delivery_duration(df).denominator == 1
    assert kpi.avg_processing_time(df).denominator == 1


# ======================= PART B =======================
# ---- helpers for review tests ----
def write_reviews(tmp_path, rows):
    cols = ["review_id", "order_id", "review_score",
            "review_creation_date", "review_answer_timestamp"]
    p = tmp_path / "reviews.csv"
    pd.DataFrame(rows, columns=cols).to_csv(p, index=False)
    return p


def latest_score(tmp_path, rows, order_id="o1"):
    r = kpi.load_reviews("latest", write_reviews(tmp_path, rows))
    assert r["order_id"].is_unique
    return float(r.set_index("order_id").loc[order_id, "review_score"])


# ---- negative / invalid durations ----
def test_negative_delivery_duration_excluded():
    df = make_orders([("a", *OK),
                      ("b", "delivered", "2018-01-05", "2018-01-06", "2018-01-02", "2018-01-10")])
    d = kpi.avg_delivery_duration(df)
    assert d.denominator == 1 and d.value == pytest.approx(4.0)
    assert d.exclusion_reasons["delivery before purchase (negative duration)"] == 1


def test_carrier_before_purchase_excluded_from_processing_only():
    df = make_orders([("a", *OK),
                      ("b", "delivered", "2018-01-05", "2018-01-03", "2018-01-08", "2018-01-10")])
    p, d = kpi.avg_processing_time(df), kpi.avg_delivery_duration(df)
    assert p.denominator == 1 and p.value == pytest.approx(1.0)
    assert p.exclusion_reasons["carrier date before purchase (DQ-05)"] == 1
    assert d.denominator == 2


def test_zero_duration_is_kept():
    df = make_orders([("a", *OK),
                      ("b", "delivered", "2018-01-01", "2018-01-01", "2018-01-01", "2018-01-10")])
    d, p = kpi.avg_delivery_duration(df), kpi.avg_processing_time(df)
    assert d.denominator == 2 and d.value == pytest.approx(2.0)
    assert p.denominator == 2 and p.value == pytest.approx(0.5)


# ---- early / on-date / late ----
EARLY = ("e", "delivered", "2018-01-01", "2018-01-02", "2018-01-05", "2018-01-10")
ONDATE = ("o", "delivered", "2018-01-01", "2018-01-02", "2018-01-10 15:00", "2018-01-10")
LATE = ("l", "delivered", "2018-01-01", "2018-01-02", "2018-01-12", "2018-01-10")


def test_delay_classification_groups():
    df = make_orders([EARLY, ONDATE, LATE])
    reviews = pd.DataFrame({"order_id": ["e", "o", "l"], "review_score": [5, 4, 1]})
    r = kpi.rated_orders(df, reviews).set_index("order_id")
    assert r.loc["e", "delivery_group"] == "on_time"
    assert r.loc["o", "delivery_group"] == "on_time"   # same calendar day = on time
    assert r.loc["l", "delivery_group"] == "late"


def test_on_time_rate_and_avg_delay():
    df = make_orders([EARLY, ONDATE, LATE])      # delays: -5, 0, +2
    o, a = kpi.on_time_rate(df), kpi.avg_delay(df)
    assert o.denominator == 3 and o.value == pytest.approx(200 / 3)
    assert a.denominator == 3 and a.value == pytest.approx(-1.0)


# ---- latest review selection and tie-breaking ----
def test_latest_review_by_answer_timestamp(tmp_path):
    rows = [("r2", "o1", 5, "2018-01-04", "2018-01-05"),
            ("r1", "o1", 1, "2018-01-02", "2018-01-03")]
    assert latest_score(tmp_path, rows) == 5


def test_latest_review_falls_back_to_creation_date(tmp_path):
    rows = [("r1", "o1", 2, "2018-01-01", "2018-01-02"),
            ("r2", "o1", 4, "2018-01-10", None)]
    assert latest_score(tmp_path, rows) == 4


def test_tie_on_answer_timestamp_uses_creation_date(tmp_path):
    rows = [("r2", "o1", 3, "2018-01-02", "2018-01-05"),
            ("r1", "o1", 1, "2018-01-01", "2018-01-05")]
    assert latest_score(tmp_path, rows) == 3


def test_tie_on_both_dates_uses_review_id(tmp_path):
    rows = [("r_b", "o1", 4, "2018-01-01", "2018-01-05"),
            ("r_a", "o1", 2, "2018-01-01", "2018-01-05")]
    assert latest_score(tmp_path, rows) == 4


def test_review_without_dates_counts_as_oldest(tmp_path):
    rows = [("r2", "o1", 5, "2018-01-01", "2018-01-02"),
            ("r1", "o1", 1, None, None)]
    assert latest_score(tmp_path, rows) == 5


def test_mean_rule_sensitivity(tmp_path):
    rows = [("r1", "o1", 1, "2018-01-01", "2018-01-02"),
            ("r2", "o1", 5, "2018-01-03", "2018-01-04")]
    r = kpi.load_reviews("mean", write_reviews(tmp_path, rows))
    assert float(r.set_index("order_id").loc["o1", "review_score"]) == pytest.approx(3.0)


def test_invalid_rule_raises(tmp_path):
    rows = [("r1", "o1", 1, "2018-01-01", "2018-01-02")]
    with pytest.raises(ValueError):
        kpi.load_reviews("bogus", write_reviews(tmp_path, rows))


# ---- missing / invalid review scores ----
def test_missing_and_invalid_scores_are_excluded_and_counted():
    df = make_orders([(f"o{i}", *OK) for i in range(1, 8)])
    reviews = pd.DataFrame({
        "order_id": ["o1", "o2", "o3", "o4", "o5", "o7"],     # o6 has no review row
        "review_score": [5, float("nan"), 0, 6, 3.5, 4]})
    r = kpi.rated_orders(df, reviews)
    assert sorted(r["order_id"]) == ["o1", "o7"]
    assert r.attrs["eligible_delivered"] == 7
    assert r.attrs["without_review"] == 1
    assert r.attrs["missing_score"] == 1
    assert r.attrs["invalid_score"] == 3


def test_unparseable_score_becomes_missing(tmp_path):
    rows = [("r1", "o1", "abc", "2018-01-01", "2018-01-02"),
            ("r2", "o2", 4, "2018-01-01", "2018-01-02")]
    reviews = kpi.load_reviews("latest", write_reviews(tmp_path, rows))
    assert pd.isna(reviews.set_index("order_id").loc["o1", "review_score"])
    r = kpi.rated_orders(make_orders([("o1", *OK), ("o2", *OK)]), reviews)
    assert len(r) == 1 and r.attrs["missing_score"] == 1


def test_orders_without_estimate_not_eligible_for_rating():
    df = make_orders([("a", *OK),
                      ("b", "delivered", "2018-01-01", "2018-01-02", "2018-01-05", None)])
    reviews = pd.DataFrame({"order_id": ["a", "b"], "review_score": [5, 4]})
    r = kpi.rated_orders(df, reviews)
    assert r.attrs["eligible_delivered"] == 1 and len(r) == 1


# ---- orders with multiple reviews (end to end) ----
def test_multiple_reviews_counted_once_per_order(tmp_path):
    df = make_orders([("a", *OK),
                      ("b", "delivered", "2018-01-01", "2018-01-02", "2018-01-12", "2018-01-10")])
    rows = [("r1", "a", 1, "2018-01-06", "2018-01-07"),
            ("r2", "a", 5, "2018-01-08", "2018-01-09"),
            ("r3", "b", 2, "2018-01-13", "2018-01-14")]
    reviews = kpi.load_reviews("latest", write_reviews(tmp_path, rows))
    t = kpi.rating_comparison(df, reviews).set_index("delivery_group")
    assert t["orders"].sum() == 2
    assert t.loc["on_time", "avg_rating"] == pytest.approx(5.0)
    assert t.loc["late", "avg_rating"] == pytest.approx(2.0)


def test_rating_gap():
    df = make_orders([("a", *OK),
                      ("b", "delivered", "2018-01-01", "2018-01-02", "2018-01-12", "2018-01-10")])
    reviews = pd.DataFrame({"order_id": ["a", "b"], "review_score": [5, 1]})
    assert kpi.rating_gap(df, reviews) == pytest.approx(4.0)


# ---- DQ-06 sensitivity ----
def test_dq06_sensitivity():
    df = make_orders([("a", *OK),
                      ("b", "delivered", "2018-01-01", "2018-01-03", "2018-01-05", "2018-01-10")])
    df["flag_carrier_before_approval"] = [False, True]
    s = kpi.processing_time_sensitivity(df)
    assert s["including_dq06_n"] == 2 and s["including_dq06_value"] == pytest.approx(1.5)
    assert s["excluding_dq06_n"] == 1 and s["excluding_dq06_value"] == pytest.approx(1.0)
    assert s["dq06_orders_in_kpi"] == 1
    assert s["difference_days"] == pytest.approx(0.5)

# ---- empty eligible populations ----
def test_empty_eligible_population_gives_nan_and_zero_denominator():
    df = make_orders([("a", "shipped", "2018-01-01", "2018-01-02", "2018-01-05", "2018-01-10")])
    d, p = kpi.avg_delivery_duration(df), kpi.avg_processing_time(df)
    assert d.denominator == 0 and pd.isna(d.value)
    assert p.denominator == 0 and pd.isna(p.value)


def test_no_reviews_means_no_rated_orders():
    df = make_orders([("a", *OK)])
    reviews = pd.DataFrame({"order_id": pd.Series([], dtype=str),
                            "review_score": pd.Series([], dtype=float)})
    r = kpi.rated_orders(df, reviews)
    assert len(r) == 0
    assert r.attrs["eligible_delivered"] == 1 and r.attrs["without_review"] == 1


# ---- rating segment coverage edge case ----
def test_segment_with_eligible_orders_but_no_valid_review_is_kept():
    df = make_orders([("o1", *OK), ("o2", *OK)])
    df["state"] = ["SP", "RJ"]
    reviews = pd.DataFrame({"order_id": ["o1"], "review_score": [5.0]})
    t = kpi.rating_segment_table(df, reviews, "state").set_index(["state", "delivery_group"])
    rj = t.loc[("RJ", "on_time")]
    assert rj["total_eligible_orders"] == 1
    assert rj["orders_with_valid_rating"] == 0
    assert rj["orders_excluded_missing_or_invalid_rating"] == 1
    assert rj["orders"] == 0 and pd.isna(rj["avg_rating"])
    sp = t.loc[("SP", "on_time")]
    assert sp["orders_with_valid_rating"] == 1 and sp["avg_rating"] == 5.0
