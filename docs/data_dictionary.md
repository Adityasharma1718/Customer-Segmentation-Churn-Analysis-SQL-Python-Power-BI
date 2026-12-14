# Data dictionary

All processed CSVs use a header row and UTF-8. Currency values are GBP;
fractional rates use **0–1**, not 0–100. Date fields use `YYYY-MM-DD`, month
keys use `YYYY-MM`, and transaction timestamps use `YYYY-MM-DDTHH:MM:SS`.
IDs should be imported as text. Source and derived data follow CC BY 4.0 attribution.

## Source transaction schema

| Column | Type | Meaning |
|---|---|---|
| `source_row_id` | integer | Deterministic row order assigned after combining both sheets |
| `invoice` | text | Invoice identifier; `C` prefix identifies cancellations |
| `stock_code` | text | Product or service code |
| `description` | text, nullable | Item description |
| `quantity` | numeric | Units on the line |
| `invoice_date` | datetime | Original transaction timestamp |
| `unit_price` | numeric | Unit price in GBP |
| `customer_id` | text, nullable in raw | Anonymized source customer identifier |
| `country` | text | Country on the transaction |
| `revenue_pence` | integer, clean only | Rounded positive line value in pence |
| `revenue` | numeric, clean only | `revenue_pence / 100` |

The compact `sales_sample.csv` contains a deterministic sample of up to 1,000
cleaned lines for inspection. It is **not** the input used to calculate the
headline KPIs. Full transaction-level exports can be regenerated locally.

## `customer_rfm.csv` — one row per eligible customer

| Column | Type | Definition |
|---|---|---|
| `customer_id` | text | Unique customer key |
| `country` | text | Country of latest eligible transaction |
| `first_purchase_date` | date | Earliest observed eligible purchase |
| `last_purchase_date` | date | Latest eligible purchase |
| `recency_days` | integer | Snapshot date minus last purchase date |
| `frequency` | integer | Number of distinct eligible invoices |
| `monetary` | decimal | Sum of positive eligible line values, GBP |
| `tenure_days` | integer | Snapshot date minus first observed purchase date |
| `r_score` | integer 1–5 | Higher means more recent |
| `f_score` | integer 1–5 | Higher means more invoices |
| `m_score` | integer 1–5 | Higher means higher observed sales value |
| `rfm_score` | text | Concatenated R/F/M scores |
| `segment` | text | One of six priority-rule segments |
| `is_churned` | integer 0/1 | 1 if recency is strictly greater than 90 |
| `lifecycle_status` | text | Active, At Risk (61–90 days), or Churned |
| `snapshot_date` | date | Fixed historical evaluation date |

## Aggregate tables

| File / grain | Fields | Notes |
|---|---|---|
| `monthly_sales.csv`: month × transaction country | `year_month`, `country`, `revenue`, `orders`, `active_customers` | Revenue is additive; customer counts are not additive over time. Orders/customers are distinct within the group. Final month is partial. |
| `segment_summary.csv`: segment | `segment`, `customers`, `revenue`, `customer_share`, `revenue_share`, `churned_customers`, `churn_rate`, `avg_recency`, `avg_frequency`, `avg_monetary` | Snapshot segmentation; historical value grouped by current segment. |
| `country_summary.csv`: latest customer country | `country`, `customers`, `revenue`, `churned_customers`, `churn_rate` | Whole customer history attributed to latest country. |
| `churn_sensitivity.csv`: threshold | `threshold_days`, `churned_customers`, `total_customers`, `churn_rate` | Thresholds 30, 60, 90, 120 and 180, same final snapshot. |
| `historical_churn.csv`: completed month | `year_month`, `as_of_date`, `total_customers`, `churned_customers`, `churn_rate`, `threshold_days` | Each row uses only purchases before its as-of date. |
| `cohort_retention.csv`: cohort × observed month | `cohort_month`, `period_number`, `active_customers`, `cohort_size`, `retention_rate`, `period_month` | Month 0 is first observed purchase month; excludes unobserved/final partial periods. |

## Audit files

- `reports/source_manifest.json`: source URL, DOI, license, workbook bytes and SHA-256.
- `reports/metrics.json`: actual full-run KPIs, boundaries of the observation window and validation indicators.
- `reports/data_quality.json`: per-sheet counts and mutually exclusive exclusion counts.
- `reports/score_boundaries.json`: exact quintile cut points used for R, F and M.
- `reports/validation.md`: executed checks, native-engine checks still unavailable and reproducibility notes.

See [methodology](methodology.md) for formulas, boundary conditions and the
distinction between the `segment` and `lifecycle_status` fields.
