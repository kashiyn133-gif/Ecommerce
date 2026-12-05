# Dataset Description and Analytical Methodology
**Project:** E-commerce Delivery & Logistics Performance Analysis  
**Contribution:** M1 – Data Engineer

## 1. Dataset Description

### 1.1 Data Source

This project uses the Brazilian E-Commerce Public Dataset by Olist, obtained from Kaggle:

https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce

The dataset contains anonymised Brazilian e-commerce transaction records, including customer information, orders, products, sellers, payments, reviews and delivery-related timestamps.

The dataset was downloaded on 15 November 2026 at 9:05:21 PM IST. It is distributed under the CC BY-NC-SA 4.0 licence.

### 1.2 Dataset Structure

The original dataset consists of nine CSV files containing 1,550,922 records in total, including duplicate geolocation records.

| Source table | Records |
|---|---:|
| Customers | 99,441 |
| Geolocation | 1,000,163 |
| Order items | 112,650 |
| Payments | 103,886 |
| Reviews | 99,224 |
| Orders | 99,441 |
| Products | 32,951 |
| Sellers | 3,095 |
| Category translation | 71 |
| **Total** | **1,550,922** |

The order records cover purchases from 4 September 2016 to 17 October 2018.

The dataset contains information at different levels of detail. For example, the orders table represents individual orders, while the order-items table contains individual products associated with orders. This distinction is important when joining tables and calculating order-level metrics because one order may contain multiple items.

### 1.3 Field Availability and Limitations

The dataset supports analysis of delivery performance, order status, customer and seller locations, product categories, freight fees and customer ratings.

However, some operational fields are unavailable or incomplete.

| Field | Availability | Implication |
|---|---|---|
| Order and customer identifiers | Available | Supports order and customer analysis |
| Purchase timestamp | Available | Supports order-date analysis |
| Dispatch timestamp | Partial | Some orders lack dispatch information |
| Estimated delivery date | Available | Used as the promised delivery reference |
| Actual delivery timestamp | Partial | Missing for some orders |
| Order status | Available | Supports delivered and cancelled order analysis |
| Cancellation reason | Missing | Cancellation causes cannot be directly investigated |
| Product category | Partial | Some products have missing categories |
| Carrier identity | Missing | Direct carrier-level performance comparison is not supported |
| Customer and seller locations | Available | Supports geographical comparisons |
| Geographic coordinates | Partial | ZIP-prefix-based coordinates do not establish actual delivery routes |
| Actual delivery distance | Missing | Verified shipment distance analysis is not supported |
| Freight fee | Available | Recorded at order-item level |
| Customer rating | Available | Multiple reviews per order require a documented selection rule |

Customer and seller locations are treated as separate geographical dimensions. Customer location is not automatically assumed to be the verified delivery destination, and seller location is not automatically assumed to be the dispatch warehouse.

Freight fees are recorded at the order-item level and must be aggregated carefully when calculating order-level values.

The dataset is historical and covers 2016–2018. Findings should therefore be interpreted within the scope of the available records rather than as a representation of current e-commerce delivery performance.

## 2. Data and Analytical Methodology

### 2.1 Data Ingestion and Storage

The original CSV files were preserved in `data/raw` without modification.

Python and Pandas were used for data inspection and ingestion, while PostgreSQL was used as the relational database. The ingestion process is implemented in `src/ingest.py` to make database loading reproducible.

Database credentials are maintained outside version control. SQL schema definitions and analytical views are stored in the `sql/` directory.

### 2.2 Data Dictionary and Field Assessment

A data dictionary was created to document the nine source tables and their columns.

The Excel data dictionary contains 52 entries and records:

- Table and column names
- Data types
- Column meanings
- Example values
- Missing-value percentages
- Additional notes

A separate field availability assessment documents whether the fields required for the analysis are available, partially available or missing.

### 2.3 Table Grain and SQL Views

The source tables have different levels of granularity. Orders, order items, payments and reviews cannot be joined indiscriminately without considering their relationships.

SQL views were created to provide analytical access to order-level delivery information and related order, item, payment and review summaries.

The views account for the possibility of multiple item, payment or review records per order. This helps prevent accidental multiplication of order counts during analytical joins.

### 2.4 Delivery KPI Population

Delivery performance calculations use delivered orders with valid actual customer-delivery timestamps.

The observed population is:

- Delivered orders: 96,478
- Eligible delivered orders: 96,470
- Excluded delivered orders with missing actual customer-delivery timestamps: 8

Non-delivered orders are excluded from delivery-duration and delivery-timing calculations.

The denominator for the delivery-timing categories and on-time delivery rate is 96,470 eligible delivered orders.

### 2.5 Delivery KPI Definitions

**Actual delivery duration**

The elapsed time in days between the purchase timestamp and the actual customer-delivery timestamp.

**Estimated delivery duration**

The elapsed time in days between the purchase timestamp and the estimated delivery timestamp.

**Delivery delay**

The difference between the calendar date of actual customer delivery and the calendar date of estimated delivery.

- Negative delay: delivered early.
- Zero delay: delivered on the estimated date.
- Positive delay: delivered late.

Delivery timing is classified into three categories:

- Early
- On-date
- Late

**On-time delivery rate**

On-time delivery includes both early and on-date deliveries.

On-time delivery rate is calculated as:

(On-time delivered orders / Eligible delivered orders) × 100

### 2.6 Delivery Performance Results

The validated delivery results are:

| Metric | Result |
|---|---:|
| Eligible delivered orders | 96,470 |
| Early deliveries | 88,644 |
| On-date deliveries | 1,292 |
| Late deliveries | 6,534 |
| On-time deliveries | 89,936 |
| On-time delivery rate | 93.23% |
| Late delivery rate | 6.77% |
| Average actual delivery duration | 12.56 days |
| Average estimated delivery duration | 23.74 days |
| Average delivery delay | -11.88 days |

The delivery timing percentages are calculated using the eligible delivered order population as the denominator.

### 2.7 Validation and Reproducibility

SQL analytical views were compared against the processed delivery-performance CSV.

The reconciliation confirmed:

- 96,470 eligible delivered records in both sources.
- Matching counts for early, on-date and late deliveries.
- Matching average actual delivery duration, estimated delivery duration and delivery delay when rounded to two decimal places.
- No missing values in the three delivery metric columns of the processed CSV.

The reconciliation results are documented in `docs/sql_csv_reconciliation.md`.

The SQL schema, views and rebuild scripts are maintained in the repository to support reproducibility.

### 2.8 Analytical Limitations

The following limitations must be considered when interpreting the findings:

1. The dataset covers historical transactions from 2016 to 2018.
2. Eight delivered orders without actual customer-delivery timestamps are excluded from delivery KPI calculations.
3. Non-delivered orders are excluded from delivery-duration and delivery-timing calculations.
4. Delivery timing uses calendar-date comparisons, whereas delivery-duration metrics use elapsed time.
5. Carrier identity and actual delivery distance are unavailable.
6. ZIP-prefix-based coordinates provide approximate geographical information and do not establish verified shipment routes.
7. Product category information is incomplete.
8. Multiple reviews may be associated with an order, so rating analysis requires a documented review-selection rule.
9. The analysis identifies observed patterns and associations. It does not establish that a particular factor caused delivery delays.

These limitations define the scope of conclusions that can reasonably be drawn from the dataset.

---

**Prepared by:** M1 – Data Engineer  
**Project:** E-commerce Delivery & Logistics Performance Analysis