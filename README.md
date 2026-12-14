<div align="center">

# Customer Segmentation & Churn Analysis

### From transaction history to customer retention decisions

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![SQL Server](https://img.shields.io/badge/SQL_Server-CC2927?style=flat-square)
![Power BI](https://img.shields.io/badge/Power_BI-F2C811?style=flat-square&logo=powerbi&logoColor=black)
![pandas](https://img.shields.io/badge/pandas-150458?style=flat-square&logo=pandas&logoColor=white)
![License](https://img.shields.io/badge/Code-MIT-007F82?style=flat-square)
![Data](https://img.shields.io/badge/Data-CC_BY_4.0-007F82?style=flat-square)

**Aditya Sharma** · Retail analytics portfolio

[Findings](#findings-that-guide-decisions) · [Run the project](#run-the-project) · [Power BI](#power-bi-report) · [Methodology](docs/methodology.md) · [Validation](reports/validation.md)

</div>

An independently reconstructed analytics project using **1.07 million retail
transaction rows** to understand customer value, purchasing frequency and
inactivity. It combines auditable Python analysis, SQL Server scripts and an
editable Power BI report project, with every headline number traceable to a
saved output.

| Eligible customers | Positive sales | Inactive for >90 days | Distinct invoices |
|---:|---:|---:|---:|
| **5,878** | **£17,374,804.25** | **50.85%** | **36,969** |

**Scope:** UCI Online Retail II, 1 December 2009–9 December 2011. Snapshot:
**10 December 2011**. Sales are positive purchases from identified customers,
after exclusions; they are **not net company revenue**. Inactivity is a
defined business rule, not a confirmed permanent departure.

![Customer analytics overview with actual project results](assets/business_overview.png)

*Analytical preview rendered from the actual outputs using Python. The editable
Power BI report source is in [`powerbi/`](powerbi/); this image is not a Power BI
Desktop screenshot.*

## Business questions

- Which customers contribute the most observed sales value?
- Which customers are inactive, and which should be considered for early intervention?
- How do segment sizes, purchase patterns and historical inactivity change?
- How much does the headline churn rate depend on the threshold we choose?

## Findings that guide decisions

### 1. A small customer group contributes most of the observed value

**1,268 Champions represent 21.57% of customers and 67.89% of positive sales.**
They contributed **£11,795,212.16** over the observation window. This supports
prioritizing service quality and relevant offers for high-value repeat
customers. It does not prove that discounts would improve retention.

### 2. Inactivity is substantial, but an early-intervention group is visible

At the fixed snapshot, **2,989 customers** had not purchased for more than 90
days. A separate group of **513 customers** was at **61–90 days**. These
customers are candidates for a measured re-engagement experiment before they
cross the operational threshold.

### 3. The threshold materially changes the story

The inactivity rate is **59.58% at 60 days**, **50.85% at 90 days** and
**40.85% at 180 days**. This is why the project publishes a sensitivity table
instead of treating one definition as universal.

See the [business findings and proposed actions](reports/business_insights.md)
for segment-level details, interpretation limits and a suggested experiment.

## What is included

| Component | Deliverable |
|---|---|
| Data preparation | Both original workbook sheets, normalized types, prioritized exclusions and row-count reconciliation |
| Python analysis | Reusable pipeline for RFM, six segments, inactivity flags, historical churn and cohort activity |
| SQL Server | Five ordered scripts for import, cleaning/audit, RFM, business analysis and database checks |
| Jupyter | Two executed notebooks with explanations, assertions, tables and charts |
| Power BI | Editable `.pbip` with three pages, 30 visuals, four import tables and 14 DAX measures |
| Reporting | Customer/aggregate CSVs, actual metrics, exclusion audit and exact score boundaries |
| Documentation | Methodology, setup, data dictionary, business insights and interview walkthrough |
| Verification | 11 analytical unit tests, full-data reconciliation and Power BI structural validation |

## Workflow

```mermaid
flowchart TD
    A[Official UCI workbook] --> B[Normalize and audit transactions]
    B --> C[Eligible customer purchases]
    C --> D[Customer RFM and inactivity]
    C --> E[Monthly sales and cohort activity]
    D --> F[Validated CSV outputs]
    E --> F
    F --> G[Power BI report and analytical previews]
    F --> H[Business findings and recommendations]
```

The **executed reference run uses Python**. The SQL Server route is provided
as an equivalent database implementation with documented expected values;
native SQL execution was not available in the build environment.

## Run the project

Use Python **3.11 or 3.12**. The verified run used Python 3.12, pandas 2.2.3,
NumPy 2.3.5 and openpyxl 3.1.5.

```bash
git clone https://github.com/Adityasharma1718/Customer-Segmentation-Churn-Analysis-SQL-Python-Power-BI.git
cd Customer-Segmentation-Churn-Analysis-SQL-Python-Power-BI
python -m venv .venv
```

Activate the environment:

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
source .venv/bin/activate
```

Then install and run:

```bash
python -m pip install -r requirements.txt
python scripts/download_data.py
python scripts/run_analysis.py
python -m unittest discover -s tests -v
python scripts/render_assets.py
```

The official workbook is approximately 44 MB and reading both sheets can take
several minutes. The downloader verifies its SHA-256 before use. Large raw
and transaction-level files are excluded from Git; the **complete customer
table and compact analytical outputs are already committed**.

Optional SQL staging and complete cleaned transaction export:

```bash
python scripts/run_analysis.py --export-sql --export-cleaned
```

This writes `data/raw/retail_staging.csv` and
`data/processed/clean_transactions.csv.gz`. Follow [`sql/README.md`](sql/README.md)
to execute the five database scripts in order.

To regenerate and execute the notebooks:

```bash
python scripts/build_notebooks.py
```

See [setup and troubleshooting](docs/setup.md) for paths, dependencies and
the fastest way to inspect the project without downloading the workbook.

## Power BI report

The repository contains an actual text-based **Power BI Project**, not a
renamed image or dummy `.pbix` file.

| Page | Focus |
|---|---|
| **Executive Overview** | Positive sales, customers, inactivity, customer value and sales trend |
| **Customer Segments** | Country/segment slicers, selected-customer KPIs and segment comparisons |
| **Retention and Churn** | Intervention group, inactivity history, threshold sensitivity and lifecycle mix |

After downloading the **whole repository**, run:

```powershell
python powerbi/configure_data_path.py
```

Open **[`powerbi/Retail.pbip`](powerbi/Retail.pbip)** in current standard
Power BI Desktop for Windows, then select **Refresh**. All four source CSVs
are included. The report needs no raw-workbook download for this step.

**Validation boundary:** Microsoft JSON-schema checks, report bindings, page
bounds and CSV contracts passed. **Desktop opening, rendering, DAX/M execution
and refresh have not been verified here.** No `.pbix` binary is included.
After a successful Desktop refresh, the project can be saved as `.pbix`.
Detailed instructions are in the [Power BI guide](powerbi/README.md).

## RFM and inactivity rules

| Dimension | Meaning | Higher score means |
|---|---|---|
| Recency | Days since last eligible purchase at the fixed snapshot | More recent purchase |
| Frequency | Distinct eligible invoices per customer | More repeat orders |
| Monetary | Positive purchase value in GBP | Higher observed value |

Scores preserve ties at continuous quintile boundaries. Ordered rules create
**Champions, Loyal, New, Needs Attention, At Risk and Lost**. The separate
inactivity flag uses **`recency_days > 90`**, so exactly 90 days is not flagged.

The RFM segment **At Risk** means **91–180 days** under these rules. The
separate lifecycle field's **At Risk** means **61–90 days**. This distinction
is explicit in the report and [methodology](docs/methodology.md).

![Threshold sensitivity, recency distribution and cohort activity](assets/retention_analysis.png)

## Data quality and verification

The run starts with **1,067,371** rows and retains **779,425** eligible lines:

| Sequential exclusion | Removed rows |
|---|---:|
| Exact normalized duplicate business rows | 34,335 |
| Missing customer identifier | 235,151 |
| Invalid dates or missing invoice | 0 |
| Cancellation invoices | 18,390 |
| Additional invalid/nonpositive quantity | 0 |
| Invalid/nonpositive unit price | 70 |

The exclusion counts reconcile exactly. Customer, segment and monthly sales
totals agree at **1,737,480,425 pence**. Meaningful tests cover the strict
90-day boundary, tied scores, invoice counts, duplicate exclusions, country
tie-breaking, historical information leakage and censored cohort periods.

[Validation evidence](reports/validation.md) · [Machine-readable metrics](reports/metrics.json)
· [Data-quality audit](reports/data_quality.json) · [Data dictionary](docs/data_dictionary.md)

## Repository guide

| Location | Start here for |
|---|---|
| [`notebooks/`](notebooks/) | Guided, executed analysis |
| [`src/retail_analytics/`](src/retail_analytics/) | Core Python implementation |
| [`sql/`](sql/) | SQL Server workflow |
| [`powerbi/`](powerbi/) | Editable report, model, DAX, queries and theme |
| [`data/processed/`](data/processed/) | Full customer population and compact exports |
| [`reports/`](reports/) | Findings, metrics and validation |
| [`docs/`](docs/) | Setup, definitions and interview preparation |
| [`assets/`](assets/) | Reproducible analytical previews |
| [`tests/`](tests/) | Boundary and correctness checks |

## Sources and project context

Data: **Chen, D. (2012), Online Retail II**, UCI Machine Learning Repository,
[DOI: 10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D), licensed **CC BY 4.0**.
The data describes a UK retailer; it is not actual IKEA company data.

Learning reference: [Mansi Goel's customer analytics tutorial](https://github.com/the-mansi-goel/IKEA).
This is an independently reconstructed implementation with AI assistance,
new code/report definitions and independently calculated results. The
tutorial's figures and dashboard assets are not republished as this project's
work. See [ATTRIBUTION.md](ATTRIBUTION.md).

**Code and documentation:** [MIT](LICENSE). **Data and derived data:** CC BY 4.0.

---

**Aditya Sharma** · [GitHub](https://github.com/Adityasharma1718)
