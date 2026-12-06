# M6 KPI definitions

- On-time rate: delivered orders with actual and promised dates whose actual calendar date is on or before the promised date, divided by delivered orders with both dates.
- Cancellation rate: orders with status canceled divided by all placed orders. Unavailable orders are reported separately.
- Average delay: mean actual-minus-promised calendar days among eligible delivered orders; negative means early on average.
- Missing dates are excluded only from KPIs needing them; source rows are retained. M2 long-delivery flags remain in the main KPI and are excluded only in sensitivity analysis.
- Category segment: one row per order; one category if all items share it, Mixed categories if an order spans categories, Unknown category if missing, and No order item where applicable.
- Low-volume groups have fewer than 30 eligible delivered orders. Carrier identity and verified shipping distance are unavailable.
