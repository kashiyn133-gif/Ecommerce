# M4 Prioritized Delay Findings

Overall on-time: **93.23%** (89,936/96,470 eligible delivered orders). Cancellation: **0.63%** (625/99,441 orders). Unavailable orders are separate.

## Prioritized issues and follow-up

| dimension | segment | on-time (%) | eligible orders | gap vs overall (pp) | confidence | suggested action | follow-up metric |
|---|---|---:|---:|---:|---|---|---|
| customer_state | AL | 78.59 | 397 | -14.64 | Medium | Review city/category mix and validate local hand-offs. | On-time %, mean delivery days, eligible order count |
| purchase_month | 2018-03 | 81.04 | 7,003 | -12.19 | High | Split processing from transit; inspect peak workload. | On-time %, late %, mean processing/transit days, eligible order count |
| customer_state | MA | 82.57 | 717 | -10.66 | Medium | Review city/category mix and validate local hand-offs. | On-time %, mean delivery days, eligible order count |
| customer_state | SE | 84.78 | 335 | -8.45 | Medium | Review city/category mix and validate local hand-offs. | On-time %, mean delivery days, eligible order count |
| purchase_month | 2018-02 | 85.87 | 6,555 | -7.35 | High | Split processing from transit; inspect peak workload. | On-time %, late %, mean processing/transit days, eligible order count |
| customer_state | PI | 86.13 | 476 | -7.09 | Medium | Review city/category mix and validate local hand-offs. | On-time %, mean delivery days, eligible order count |
| customer_state | CE | 86.24 | 1,279 | -6.99 | High | Review city/category mix and validate local hand-offs. | On-time %, mean delivery days, eligible order count |
| category_segment | furniture_mattress_and_upholstery | 86.49 | 37 | -6.74 | Low | Review handling and category mix; treat small groups as exploratory. | On-time %, late %, mean delivery days, eligible order count |

Confidence is a sample-size guide, not proof of cause. State is customer destination, not a verified route. Negative average delay means early delivery on average and may hide a late tail. Groups below 30 eligible delivered orders are excluded from rankings.

## Rating association

| delivery outcome | rated orders | mean rating (1-5) | median rating |
|---|---:|---:|---:|
| On-time | 89,443 | 4.29 | 5 |
| Late | 6,381 | 2.27 | 1 |
| Canceled | 605 | 1.80 | 1 |

Rated on-time orders have a higher mean score than rated late or canceled orders in this dataset. This is an association, not evidence delivery timing caused the rating difference. Orders without reviews are excluded from rating averages.

## Robustness and recommendations

The 30-vs-50 threshold comparison retained all five leading state and month groups and four of five category groups. Excluding M2 long-delivery flags is sensitivity-only; flagged orders remain in the headline KPI.

1. Investigate the lowest high-volume months by separating processing from transit time; track both with eligible order counts.
2. Review low-rate states alongside city and category mix before selecting operational follow-up.
3. Compare rankings with long-delivery flags excluded and at a 50-order threshold; keep primary KPI values unchanged.
4. Do not infer carrier or distance performance; those fields are unavailable.
5. Monitor on-time and cancellation rates with denominators and descriptive language.
