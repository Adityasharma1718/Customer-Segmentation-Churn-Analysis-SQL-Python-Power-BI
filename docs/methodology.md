# Methodology and metric definitions

## 1. The decision this analysis supports

How should a retailer prioritize customer retention effort when it has purchase
history but no explicit subscription cancellations? The project produces a
customer-level view of observed value and inactivity, plus historical activity
summaries. It proposes segments for outreach; it does not estimate causal
campaign impact, predict churn probability or claim that a customer has
permanently left.

The original workbook is **UCI Online Retail II**, with transactions from
December 2009 through 9 December 2011. The brand is deliberately generic. See
[attribution and data licensing](../ATTRIBUTION.md).

## 2. Input, normalization and exclusion order

Both Excel sheets are read and concatenated in workbook order. A sequential
`source_row_id` preserves that order. Identifiers are treated as text; a
numeric Excel identifier ending in `.0` is normalized to its integer text.
Descriptions and country values are trimmed. Quantities and prices are parsed
as numeric, while invalid numeric values and invalid dates become missing.
The official workbook contains typed Excel dates; the project does not claim
to repair undocumented mixed date strings in that source.

Rows are excluded **in this order** so the audit counts are mutually exclusive:

1. Exact duplicates across the eight normalized business columns. The source
   row ID is excluded from this comparison; the first occurrence is kept.
2. Missing customer identifier.
3. Invalid or missing transaction date.
4. Missing invoice identifier.
5. Invoice beginning with `C`, case-insensitive, indicating a cancellation.
6. Invalid or nonpositive quantity.
7. Invalid or nonpositive unit price.

Rows with missing country are assigned `Unknown`. Missing descriptions do not
automatically disqualify an otherwise eligible sale. No customers are imputed.
The assumptions remove nonpurchase entries from the RFM population; they are
not a complete accounting reconciliation. Exact-duplicate removal assumes an
identical line is a duplicate, because the source supplies no unique line ID.

[`reports/data_quality.json`](../reports/data_quality.json) records every
exclusion and verifies that excluded plus retained rows equal the original
row count. Python is the executed reference implementation. SQL Server
scripts express the corresponding workflow and include database quality
checks; native SQL Server execution is documented separately.

## 3. Money, invoices and customer geography

For each eligible line:

```text
revenue_pence = round_to_nearest_even(quantity × unit_price × 100)
positive_sales_gbp = sum(revenue_pence) / 100
```

Rounding occurs once at the line level. Integer-pence totals prevent drift
from summing many binary floating-point values. This is **positive sales from
identified customers**. Returns, cancellations, anonymous sales and invalid
rows have been excluded, so it must not be described as net company revenue,
profit or the complete business turnover. Eligible service or postage line
items are not separately removed.

An invoice can contain many product lines. Frequency is the number of distinct
invoice IDs for a customer, not the number of lines or total quantity.

Customer geography is the country on the customer's latest eligible
transaction, breaking equal timestamps by original row order.
`country_summary.csv` allocates all that customer's observed sales to this
latest country. `monthly_sales.csv` instead uses each transaction's recorded
country. These are different reporting questions and should not be mixed.

Distinct customers and distinct orders are nonadditive across arbitrary
groups. In particular, summing monthly active-customer counts does not yield
the number of unique customers over the full period. A customer's activity
in multiple countries can also appear in multiple monthly-country groups.

## 4. RFM at a fixed, historical snapshot

The snapshot is the day after the latest valid source transaction date:
**10 December 2011**. The current computer date is never used. This makes the
analysis reproducible and avoids classifying every historical customer as
inactive simply because the workbook is old.

| Metric | Definition |
|---|---|
| Recency | Calendar days from last eligible purchase date to the snapshot |
| Frequency | Distinct eligible invoices over the observation window |
| Monetary | Sum of eligible positive line values in GBP |
| Tenure | Calendar days from first observed eligible purchase to the snapshot |
| RFM score | Concatenated R, F and M scores, such as `545`; a label, not a probability |

For each metric, the implementation computes continuous 20th, 40th, 60th and
80th percentile boundaries. Values at or below a boundary go in the lower
bin. Frequency and monetary scores increase from 1 to 5; recency scores are
reversed so a more recent purchase earns a higher score. Equal values receive
equal scores, even when this produces uneven group sizes. The actual
boundaries are saved in [`score_boundaries.json`](../reports/score_boundaries.json).

### Six mutually exclusive segments

Rules are applied in the following priority order. Once a rule matches, later
rules do not apply.

| Priority | Segment | Rule |
|---:|---|---|
| 1 | Lost | Recency greater than 180 days |
| 2 | At Risk | Remaining customers with recency greater than 90 days |
| 3 | Champions | R, F and M scores all at least 4 |
| 4 | Loyal | Remaining customers with frequency score at least 4 |
| 5 | New | Remaining customers with recency at most 30 days and exactly one invoice |
| 6 | Needs Attention | All remaining customers |

These are transparent business rules rather than learned clusters. The
segment name **At Risk** here means a dormant 91–180-day group suitable for
win-back consideration. It is already inactive under the separate 90-day
churn rule. **Lost** is also a working label, not proof of permanent loss.

## 5. Churn and lifecycle

```text
is_churned = recency_days > 90
churn_rate = number of flagged customers / all eligible customers
```

The boundary is strict: a customer at exactly 90 days is not flagged. At 91
days the customer is flagged. The denominator contains customers with at
least one eligible identified purchase, not everyone appearing anywhere in
the raw workbook.

The additional `lifecycle_status` field supports a simple operational view:

| Lifecycle status | Recency |
|---|---:|
| Active | 0–60 days |
| At Risk | 61–90 days |
| Churned | Greater than 90 days |

**Segment and lifecycle are separate attributes.** A 75-day customer can be
Loyal in the RFM segmentation and At Risk in the lifecycle. A 110-day customer
is At Risk in segmentation and Churned in lifecycle. Visuals and discussions
must identify which field they use.

`churn_sensitivity.csv` repeats the calculation at 30, 60, 90, 120 and 180 days.
Those rates show how dependent the result is on the business rule. There is
no externally validated churn label or model accuracy score in this project.

## 6. Historical snapshots without future information

For each completed month, the pipeline takes the first day of the following
month as its snapshot. It considers only transactions before that date, finds
each known customer's last purchase and applies the same strict 90-day rule.
The denominator is the number of customers observed by that time.

The final December 2011 period is incomplete and is omitted from historical
month-end snapshots. Monthly sales still include 1–9 December, marked as a
partial period in the overview chart. A comparison of that partial month with
full November would be misleading.

Low inactivity rates at the start of the dataset partly reflect the limited
observation window: earlier purchases and already inactive customers are not
visible. The early trend is not proof that a retention program improved.

## 7. Cohort activity

A customer's cohort is the month of their **first observed eligible purchase**.
For every fully observed month after that, the activity rate is:

```text
distinct cohort customers purchasing in the period / cohort's original size
```

Observed months with no activity are recorded as zero. Future/unobserved
months are omitted, rather than filled with zero. The incomplete final month
is also omitted. A customer may leave and return, so these values describe
repeat-purchase activity, not monotonic subscription survival. The first
cohort may contain established customers whose earlier history is outside
the dataset.

## 8. How to use the findings responsibly

Customer value is historical, not predicted lifetime value. Segment
differences are descriptive, not causal. A high historical contribution from
a segment supports prioritization, but does not prove a discount will retain
it. Validate outreach with a holdout group and measure incremental repeat
purchases, margin and contact cost before expanding a campaign.

The dataset is old and specific to a giftware retailer with some wholesale
customers. Its purchase cycle, geography mix and seasonality should not be
assumed to represent a contemporary subscription product or every retailer.
