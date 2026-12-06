# M4 Prioritized Delay Findings

Overall on-time rate: **93.23%** (89,936/96,470 eligible delivered orders). Cancellation rate: **0.63%** (625/99,441 all orders). Unavailable orders (609) are reported separately.

## Priority segments

| dimension | segment | on-time rate (%) | eligible orders | gap vs overall (pp) | confidence |
|---|---|---:|---:|---:|---|
| customer_state | AL | 78.59 | 397 | -14.64 | Medium |
| purchase_month | 2018-03 | 81.04 | 7003 | -12.19 | High |
| customer_state | MA | 82.57 | 717 | -10.66 | Medium |
| customer_state | SE | 84.78 | 335 | -8.45 | Medium |
| purchase_month | 2018-02 | 85.87 | 6555 | -7.35 | High |
| customer_state | PI | 86.13 | 476 | -7.09 | Medium |
| customer_state | CE | 86.24 | 1279 | -6.99 | High |
| category_segment | furniture_mattress_and_upholstery | 86.49 | 37 | -6.74 | Low |


Groups below 30 eligible delivered orders are excluded. Confidence is a sample-size guide only, not proof of causation. Customer state is not a verified route. Negative average delay means early delivery on average and may hide a late tail.

## Recommendations

1. Investigate the lowest high-volume months by separating purchase-to-carrier processing time from carrier-to-customer transit time; track both with eligible order counts.
2. Review the lowest customer-state segments alongside category mix before selecting operational follow-up.
3. Compare rankings with M2 long-delivery flags excluded and at a 50-order threshold; keep primary KPI values unchanged.
4. Do not prioritize weekday interventions unless a larger, stable gap appears. Do not infer carrier or distance performance.
5. Monitor on-time and cancellation rates with denominators; describe results as associations, not causes.
