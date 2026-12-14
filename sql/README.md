# SQL Server implementation

These original T-SQL scripts implement the same cleaning and customer segmentation rules as the Python pipeline. They give the project a readable SQL path through staging, validation, RFM calculations, and business questions.

**Validation status:** reviewed statically; not executed against a SQL Server instance in the build environment. The published dataset results are computed and tested by the Python implementation. Script `05_quality_checks.sql` contains executable SQL checks for a local SQL Server run; they are not a claim of a completed SQL Server run.

## Prerequisites

- SQL Server 2017 or later and SSMS, or another T-SQL client.
- A dedicated database selected in the query window. Database compatibility level must be at least 110 for `PERCENTILE_CONT`.
- The repository's Python environment and official source workbook.
- Read access from the SQL Server service account to the exported CSV. A path on your laptop is not automatically visible to a separate server.

`BULK INSERT` supports CSV parsing from SQL Server 2017. The scripts specify UTF-8, comma fields, quotation marks, LF row terminators and a header row. See Microsoft's [BULK INSERT documentation](https://learn.microsoft.com/en-us/sql/t-sql/statements/bulk-insert-transact-sql).

## Execution

From the repository root, generate the staging CSV along with the analysis outputs:

```bash
python scripts/run_analysis.py --export-sql
```

The export is `data/raw/retail_staging.csv`. Its columns, in order, are:

```text
source_row_id,invoice,stock_code,description,quantity,invoice_date,unit_price,customer_id,country
```

Copy it to a location the SQL Server process can read. Open `01_import_staging.sql` and replace the `@CsvPath` placeholder with that absolute path. Select your dedicated analytics database, then execute:

| Order | Script | Result |
|---|---|---|
| 1 | [01_import_staging.sql](01_import_staging.sql) | Load canonical raw rows into `retail.RawTransactions` |
| 2 | [02_clean_and_audit.sql](02_clean_and_audit.sql) | Create identified positive purchases, exclusive cleaning counts and snapshot configuration |
| 3 | [03_rfm_segmentation.sql](03_rfm_segmentation.sql) | Produce one row per customer and store scoring thresholds |
| 4 | [04_business_analysis.sql](04_business_analysis.sql) | Query segments, monthly sales, sensitivity, a contact-priority queue and historical churn |
| 5 | [05_quality_checks.sql](05_quality_checks.sql) | Check duplicates, eligibility, churn boundaries and exact monetary reconciliation |

The scripts recreate only tables in the `retail` schema. Import and output replacement operations use transactions. Rerunning the workflow replaces the previous analysis tables.

## Normalization and exclusions

The staging export contains normalized identifiers, ISO timestamps and numeric values. Identifiers such as `12345.0` are standardized to `12345`; text is trimmed, and text line breaks are replaced with spaces for CSV compatibility. Source row numbers preserve the original two-sheet order. Nulls export as empty fields.

The exact-duplicate key contains all eight business columns and excludes the source row number. Text columns use a binary collation to avoid merging values that differ only by case. Exclusion reasons are mutually exclusive and applied in this priority order:

1. Exact duplicate.
2. Missing customer identifier.
3. Missing or invalid invoice date.
4. Missing invoice identifier.
5. Cancellation invoice, identified by a case-insensitive `C` prefix.
6. Missing, invalid or nonpositive quantity.
7. Missing, invalid or nonpositive unit price.

Missing countries on eligible rows become `Unknown`. Surviving values measure identified, positive purchases. Excluded returns and cancellations are not netted against sales; sales are not profit, net sales, or predicted lifetime value.

## Calculation contract

| Metric | Definition |
|---|---|
| Snapshot date | One calendar day after the maximum valid date in the source data |
| Recency | Calendar days between the customer's latest eligible purchase and snapshot date |
| Frequency | Distinct invoice identifiers per customer |
| Monetary | Sum of purchase-line amounts, rounded per line to nearest-even integer pennies, divided by 100 |
| Country | Country on the customer's latest purchase; original source-row order breaks timestamp ties |
| Churn flag | `recency_days > 90`; a customer at exactly 90 days is not flagged |
| Lifecycle | `Active` at up to 60 days, `At Risk` at 61–90 days, `Churned` after 90 days |
| RFM scores | Continuous 20th/40th/60th/80th percentile thresholds; equal values receive equal scores; recency direction is reversed |

The monetary expression uses double precision input to follow the NumPy pipeline, then stores integer pennies. The explicit midpoint rule matters because SQL Server's ordinary [`ROUND`](https://learn.microsoft.com/en-us/sql/t-sql/functions/round-transact-sql) uses half-away-from-zero. Integer aggregates make downstream monetary reconciliation exact. Cross-engine parity still requires actually running SQL and comparing the integer totals; that execution is not available here.

[`PERCENTILE_CONT`](https://learn.microsoft.com/en-us/sql/t-sql/functions/percentile-cont-transact-sql) interpolates continuous thresholds. Scores use `<=` comparisons, so tied metrics stay in the same bucket. Some buckets can be smaller or empty when many customers share the same frequency.

The six RFM segments are assigned in priority order:

| Priority | Segment | Rule |
|---|---|---|
| 1 | Lost | Recency greater than 180 days |
| 2 | At Risk | Recency greater than 90 days, after Lost is assigned |
| 3 | Champions | Remaining customers with R, F and M scores each at least 4 |
| 4 | Loyal | Remaining customers with frequency score at least 4 |
| 5 | New | Remaining customers with recency at most 30 days and one invoice |
| 6 | Needs Attention | All remaining customers |

`segment` and `lifecycle_status` answer different questions. In particular, the **At Risk RFM segment** at 91–180 days already meets the 90-day inactivity flag. The **At Risk lifecycle status** means 61–90 days. Treat the fields by their defined rules, not by the shared label alone.

The historical query recomputes last purchase dates at each completed month-end using only transactions available before that month's next-day cutoff. It does not attach today's churn label to earlier sales. Denominators include only customers first observed by the cutoff. The last incomplete calendar month is excluded.

## Reconciliation after a local run

`05_quality_checks.sql` raises errors for broken invariants. Compare its final results with [reports/metrics.json](../reports/metrics.json):

| SQL result | Python metric key | Verified Python baseline |
|---|---|---:|
| `customers` | `customers` | 5,878 |
| `churned_customers` | `churned_customers` | 2,989 |
| `gross_sales_pence` | `revenue_pence` | 1,737,480,425 |
| `snapshot_date` | `snapshot_date` | 2011-12-10 |

Compare exclusive exclusion counts with [reports/data_quality.json](../reports/data_quality.json). The source workbook contains no embedded text line breaks or fractional-second timestamps, so the documented staging sanitization and second-level export preserve those properties. Review any discrepancy before describing SQL and Python outputs as identical.

Business analysis uses two geographic views deliberately: customer segments use the latest observed customer country, while monthly sales use each transaction's country. Summing customer counts across months counts repeat active customers more than once; it is not a unique all-period customer total.

