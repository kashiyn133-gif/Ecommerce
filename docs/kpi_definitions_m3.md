# M3 KPI Definitions (KPI Analyst B)

**Owner:** M3 - KPI Analyst (B)
**Code:** `src/kpi.py` (Python), `sql/kpi_queries.sql` (SQL), `src/run_kpi_checks.py` (cross-check)
**Tests:** `tests/test_kpi.py` (unit tests, run with `python -m pytest tests`)
**Input:** `data/interim/orders_clean.csv` from `src/clean.py` (flag, don't delete: no order is removed; each KPI states its own exclusions).

> Status: KPIs 1-3 are M3-confirmed and validated on the real data (section 4). KPIs 4-6 (on-time rate, cancellation rate, average delay) are **PROVISIONAL** until M6 confirms their definitions. They are kept here only so Python and SQL can be cross-checked for all six KPIs.

## 1. KPI definitions (M3-confirmed: KPIs 1-3)

| # | KPI | Start | End | Unit | Population (denominator) | Excluded (and why) |
|---|---|---|---|---|---|---|
| 1 | Average delivery duration | `order_purchase_timestamp` | `order_delivered_customer_date` | days, decimal | `order_status = 'delivered'` **and** purchase timestamp present **and** customer delivery date present **and** delivery date not earlier than purchase | Non-delivered orders; delivered with no delivery date (DQ-01); no purchase timestamp; delivery before purchase (negative duration) |
| 2 | Average order processing time | `order_purchase_timestamp` | `order_delivered_carrier_date` | days, decimal | `delivered`, purchase timestamp present, carrier date present, carrier date >= purchase | Non-delivered; no carrier date (DQ-03); no purchase timestamp; carrier before purchase (DQ-05, impossible) |
| 3 | Customer rating, on-time vs late | - | - | stars (1-5) | Delivered orders with a delivery date, an estimated date **and** a valid latest review score (whole number 1-5) | Non-delivered; missing dates; orders with no review; missing or invalid (outside 1-5) scores |

Days are elapsed time: `(end - start) in seconds / 86,400`. Python (`src/kpi.py`) and SQL (`sql/kpi_queries.sql`) use exactly the same eligibility conditions. Missing or invalid values cannot silently change a denominator: every exclusion is counted and printed by `run_kpi_checks.py`.

Exclusion counts on the real data:

- KPI 1: 96,470 used, 2,971 excluded (2,963 not delivered; 8 delivered with no delivery date, DQ-01; 0 with no purchase timestamp; 0 with delivery before purchase).
- KPI 2: 96,311 used, 3,130 excluded (2,963 not delivered; 2 with no carrier date, DQ-03; 0 with no purchase timestamp; 165 with carrier date before purchase, DQ-05).
- KPI 3: 96,470 eligible delivered orders; 646 have no review; 0 have a missing score; 0 have an invalid score; 89,443 on-time and 6,381 late orders are used.

**Why these choices**

- *Duration starts at purchase, not approval.* The customer experiences the wait from the moment they order, and it matches the delivery-time definition already used in `docs/delivery_kpi_methodology.md` (12.56 days).
- *Processing time ends at carrier handover, starts at purchase.* Approval is missing for more orders (DQ-04), and the dispatch date is the one already used for `processing_days` in `clean.py`. Transit time is the rest: carrier to customer.
- *Long deliveries (DQ-08) are kept in KPI 1*: they are real late orders, not errors. The mean is therefore sensitive to them; report the median as a supporting figure if needed.

### DQ-06 (carrier timestamp before approval) in KPI 2

DQ-06 flags 1,359 delivered-or-not orders in total. Only part of them are in the KPI 2 population:

| Group | Orders |
|---|---:|
| Total flagged DQ-06 | 1,359 |
| Not delivered (excluded from KPI 2) | 9 |
| Delivered but no carrier date (excluded) | 0 |
| Delivered, carrier date before purchase (DQ-05, excluded) | 165 |
| **DQ-06 orders inside the KPI 2 population** | **1,185** |

So 1,359 is the total flagged population and 1,185 is the eligible subset; the other 174 are excluded because they are not delivered (9) or already fail the DQ-05 rule (165).

Sensitivity (`reports/tables/processing_sensitivity_dq06.csv`):

| Version | Orders | Average processing time (days) |
|---|---:|---:|
| Including DQ-06 (final) | 96,311 | 3.2349 |
| Excluding DQ-06 | 95,126 | 3.2557 |
| Difference (including minus excluding) | 1,185 | -0.0208 |

**Decision: keep DQ-06 in KPI 2.** KPI 2 starts at purchase, not approval, so an approval timestamp that is later than the carrier timestamp does not make the purchase-to-carrier interval invalid. Excluding the 1,185 orders changes the average by only about 0.02 days (roughly 30 minutes).

## 2. Rating linkage rule (DQ-10) - DECISION: latest review

M2 proposed the "latest review per order" rule (`docs/data_quality_audit.md` section 2). **M3 decision: CONFIRMED - use the latest review.** Decision text for `docs/decisions_log.md`:

> DQ-10 rating rule: use the latest review per order (`review_score_latest`). Ordering exactly as in clean.py: `review_answer_timestamp`, falling back to `review_creation_date`; a review with no date counts as oldest; ties by `review_creation_date`, then `review_id`. Reason: it reflects the customer's final opinion once the delivery outcome is known and gives one whole-number score per order, so the 1-5 star distribution stays valid. Sensitivity: `review_score_mean` was also compared; the on-time-minus-late gap is about 2.02 points under both rules.

- 547 orders have more than one review, and in 202 of them the scores disagree, so the rule can change results; this is why the mean is run as a sensitivity check (`run_kpi_checks.py` prints the on-time-minus-late gap under both rules).
- `kpi.py` rebuilds the latest review from the raw review table with the same ordering as `clean.py`, and `run_kpi_checks.py` asserts it equals `review_score_latest` in `orders_clean.csv`. The SQL uses the same ordering.
- Review scores must be whole numbers from 1 to 5; missing or out-of-range scores are excluded and counted (0 found in the real data).
- On-time = delivered calendar date <= estimated calendar date; late = after it. Compared: average rating and the share of 1-5 star ratings.
- Orders with no review (768 in the full data, any status) are excluded from this KPI only; 646 of them are delivered orders with the dates needed for KPI 3.
- Wording to use: *"late orders are **associated with** lower ratings."* The comparison is descriptive, not causal.

## 3. SQL versions of all six KPIs

`sql/kpi_queries.sql` uses the same populations and returns `(kpi, value, denominator)`.

| # | KPI | Status | Definition used | Denominator |
|---|---|---|---|---|
| 1 | Avg delivery duration | M3-confirmed | section 1 | delivered + purchase and delivery timestamps, delivery >= purchase |
| 2 | Avg processing time | M3-confirmed | section 1 | delivered + purchase and carrier timestamps, carrier >= purchase |
| 3 | Avg rating on-time / late | M3-confirmed | section 1 | rated eligible delivered orders in each group |
| 4 | On-time rate | **PROVISIONAL (M6)** | % with delivered date <= estimated date | delivered + both dates |
| 5 | Cancellation rate | **PROVISIONAL (M6)** | `canceled` orders / all orders | all orders |
| 6 | Average delay | **PROVISIONAL (M6)** | mean(delivered date - estimated date) in calendar days; negative = early | delivered + both dates |

KPIs 4-6 follow M1's methodology and stay provisional until M6 confirms them. They are not finalized by M3; once M6 confirms, this document will be updated with the agreed definitions and validation results.

## 4. Cross-check (Python vs SQL) - real-data results

`python src/run_kpi_checks.py` writes `reports/tables/kpi_crosscheck.csv` with: KPI, Python value, SQL value, difference, denominator match, status. Raw (unrounded) values must agree to 1e-6 and denominators must be identical. Each of the seven expected KPIs must appear exactly once in both outputs. Anything else (a mismatch, a missing or duplicated KPI) is flagged `INVESTIGATE` and the script exits with a plain-language list of problems.

| KPI | Status | Python value (n) | SQL value (n) | Difference | Result |
|---|---|---:|---:|---:|---|
| Avg delivery duration (days) | M3-confirmed | 12.558217 (96,470) | 12.558217 (96,470) | -5.3e-14 | match |
| Avg processing time (days) | M3-confirmed | 3.234903 (96,311) | 3.234903 (96,311) | 2.5e-14 | match |
| Avg rating - on-time | M3-confirmed | 4.290386 (89,443) | 4.290386 (89,443) | 0 | match |
| Avg rating - late | M3-confirmed | 2.270491 (6,381) | 2.270491 (6,381) | 0 | match |
| On-time rate (%) | provisional (M6) | 93.226910 (96,470) | 93.226910 (96,470) | 0 | match |
| Cancellation rate (%) | provisional (M6) | 0.628513 (99,441) | 0.628513 (99,441) | 0 | match |
| Avg delay (days) | provisional (M6) | -11.875889 (96,470) | -11.875889 (96,470) | 0 | match |

All seven comparisons match, with identical denominators and differences within 1e-6. The full 1-5 star rating distribution (on-time and late order counts) is also compared Python vs SQL (`reports/tables/rating_distribution_crosscheck.csv`): all five star levels match.

Rating KPI: 96,470 eligible delivered orders; 89,443 on-time and 6,381 late have a valid review; 646 delivered orders were excluded for missing reviews.

Sanity check from `docs/delivery_kpi_methodology.md`: delivery duration 12.56 days, on-time rate 93.23%, average delay -11.88 days, on 96,470 orders. The values above agree.

## 5. Segments

`kpi.avg_delivery_duration(df, group_by=...)` (and the other KPI functions) accept any of: `region` (5 Brazilian regions from `customer_state`), `state`, `purchase_weekday`, `purchase_month`, `category`. Reports are written to `reports/tables/segments_<segment>_<kpi>.csv` for duration, processing and rating, for all five segments (including the three state files).

- Duration and processing tables show orders in the segment, orders used (the denominator) and orders excluded.
- Rating tables have one row per segment **and delivery group** (`on_time` / `late`). Coverage is calculated separately for each group: `total_eligible_orders`, `orders_with_valid_rating` and `orders_excluded_missing_or_invalid_rating`. A segment/group with eligible orders but no valid review is kept in the table (0 valid ratings, empty `avg_rating`).
- Category = category of the highest-priced item in the order (ties: lowest item id). This is a **proxy**: an order can contain items from several categories, and only the highest-priced item decides. No category becomes `unknown` (DQ-11), no items becomes `no_items` (DQ-09).
- **Carrier is not available**: the dataset has no carrier/courier identifier (`seller_id` is the seller, not the carrier), so no carrier segment is produced.

## 6. Hand check (10 orders)

`reports/tables/hand_check_10_orders.csv` lists 10 randomly sampled delivered orders (fixed seed) with raw timestamps and the Python results. **Status: PENDING independent manual verification.** The `manual_*` columns are empty and `verification_status` says so. To complete it, recompute in Excel `(carrier - purchase)`, `(customer - purchase)` in days and the calendar-day delay, fill the `manual_*` columns and compare with the `python_*` columns. This check must not be described as manually validated until that has been done.

## 7. KPI limitations (draft paragraph for the report)

Durations are elapsed days between recorded timestamps in Brazil local time, with no time-zone conversion, so very short intervals are approximate. Processing time depends on the carrier handover timestamp, which is impossible for 166 orders (before purchase; 165 of them delivered) and missing for others; these are excluded and counted. The rating KPI covers only delivered orders that were reviewed (a self-selected group), uses the latest review where several exist, and shows association, not causation. Averages are sensitive to the 4.9% of long deliveries that were kept on purpose. The dataset covers 2016-2018 and has no carrier field, so carrier-level analysis is not possible.