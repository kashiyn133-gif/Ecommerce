# Decisions Log

Team decisions for Project 1 (E-commerce Delivery & Logistics Performance Analysis).
Each decision records who decided, why, and where it is implemented, so the analysis can be reproduced and explained.

| ID | Date | Decision | Decided by | Reason | Implemented in |
|---|---|---|---|---|---|
| D-01 | 26 Nov 2026 | **DQ-10 rating rule: use the latest review per order** (`review_score_latest`). Ordering: `review_answer_timestamp`, falling back to `review_creation_date`; a review with no date counts as oldest; ties by `review_creation_date`, then `review_id`. | Proposed by M2 (Charvi), confirmed by M3 (Ali) | Reflects the customer's final opinion once the delivery outcome is known, and gives one whole-number score per order, so the 1–5 star distribution stays valid. 547 orders have more than one review and 202 of them disagree, so `review_score_mean` is kept as a sensitivity check. | `src/clean.py`, `docs/data_quality_audit.md` (section 6, v1.2), `docs/kpi_definitions_m3.md` (section 2) |
| D-02 | 6 Dec 2026 | **DQ-06 orders are kept in KPI 2 (processing time).** 1,185 of the 1,359 DQ-06 orders are in the KPI 2 population; the other 174 are not delivered (9) or already fail DQ-05 (165). | Decided by M3 (Ali), documented by M2 (Charvi) | DQ-06 is an approval-vs-carrier timing issue, while KPI 2 runs from purchase to carrier handover, so the measured interval is still valid. Excluding them changes the average by only about 0.02 days (3.2349 vs 3.2557). | `docs/kpi_definitions_m3.md` (section 1), `reports/tables/processing_sensitivity_dq06.csv`, `docs/data_quality_audit.md` (section 2, v1.3) |
| D-03 | 11 Dec 2026 | **Low-volume threshold: 30 orders.** A segment whose average or rate is based on fewer than 30 orders is flagged as low volume and kept out of rankings. | Proposed by M2 (Charvi), same threshold used by M4/M6 (`low_volume_lt30`) | 30 is the example in the Team Work Guide and is already used in M4/M6's issue list, so all segment checks use one rule. | `src/check_segments.py`, `docs/segment_checks.md`, `src/build_m4_m6_outputs.py`, `docs/data_quality_audit.md` (section 9, v1.4) |

## How to add a decision

Add a new row with the next ID (D-02, D-03, ...), today's date, who decided, the reason, and the files where it is used. Never delete an old row; if a decision changes, add a new row that says which ID it replaces.