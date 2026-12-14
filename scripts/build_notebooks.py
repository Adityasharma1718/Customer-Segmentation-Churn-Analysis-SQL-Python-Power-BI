"""Build and execute the two documented analysis notebooks from verified outputs.

Run the full analysis first. The notebooks intentionally use compact committed
outputs, so reviewers can inspect and run them without reparsing 1M Excel rows.
"""
from __future__ import annotations

from pathlib import Path
import argparse
import io
import tempfile
import nbformat as nbf
from nbclient import NotebookClient
from jupyter_client import KernelManager

ROOT = Path(__file__).resolve().parents[1]
SETUP = '''from pathlib import Path
import sys, json
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from IPython.display import display

ROOT = next(p for p in [Path.cwd(), Path.cwd().parent] if (p / "reports/metrics.json").exists())
sys.path.insert(0, str(ROOT / "src"))
from retail_analytics.pipeline import normalize_transactions, clean_transactions, score_quantiles
metrics = json.loads((ROOT / "reports/metrics.json").read_text())
quality = json.loads((ROOT / "reports/data_quality.json").read_text())
pd.set_option("display.max_columns", 20)
plt.rcParams.update({"figure.figsize": (10, 4.5), "axes.spines.top": False,
                     "axes.spines.right": False, "font.size": 10})
print("Dataset:", metrics["dataset"], "| Snapshot:", metrics["snapshot_date"])
'''


def notebook(cells):
    result = nbf.v4.new_notebook()
    result.metadata = {"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"},
                       "language_info":{"name":"python","version":"3.12"}}
    result.cells = [nbf.v4.new_markdown_cell(text) if kind == "md" else nbf.v4.new_code_cell(text)
                    for kind,text in cells]
    return result


def build():
    clean = notebook([
        ("md", """# 01 · Data quality and sales foundations
**Aditya Sharma | Customer Segmentation & Churn Analysis**

This notebook explains the full-data audit, inspects a real cleaned sample and
checks the sales aggregation. The full implementation is in
`src/retail_analytics/pipeline.py`; its executed outputs cover **both** UCI
Online Retail II sheets. The 1,000-line sample below is only for inspection.

To regenerate all inputs from the official workbook, run from the repo root:
```bash
python scripts/download_data.py
python scripts/run_analysis.py --export-sql
```
Data: [Chen (2012), UCI Online Retail II](https://doi.org/10.24432/C5CG6D), CC BY 4.0.
Money is GBP. These are historical retail observations, not IKEA company data.
"""),
        ("code", SETUP),
        ("md", """## Read both years and audit exclusions
The pipeline combines both sheets, normalizes fields and removes rows in a
fixed sequence. Counts below are mutually exclusive: a cancelled row already
removed is not counted again under negative quantity. Exact duplicates are
defined using eight business fields, ignoring the generated source row ID.
"""),
        ("code", '''display(pd.DataFrame(list(quality["sheets"].items()), columns=["Sheet", "Raw rows"]))
audit = pd.DataFrame(quality["steps"])
display(audit)
assert int(audit["removed"].sum()) + quality["clean_rows"] == quality["raw_rows"]
print(f"Reconciled: {quality['raw_rows']:,} raw = {quality['clean_rows']:,} retained + {audit.removed.sum():,} excluded.")'''),
        ("md", """## Inspect real eligible transactions
This reproducible sample contains actual cleaned rows. The pipeline does not
impute missing customer identifiers. It excludes cancellations, invalid
dates, missing invoices and nonpositive quantities/prices. Returns are not
netted against positive sales, so `revenue` must not be described as net
company revenue or profit.
"""),
        ("code", '''sample = pd.read_csv(ROOT / "data/processed/sales_sample.csv", dtype={"customer_id": str, "invoice": str, "stock_code": str})
display(sample.head(8))
assert sample.customer_id.notna().all()
assert (sample.quantity > 0).all() and (sample.unit_price > 0).all()
assert not sample.invoice.str.upper().str.startswith("C").any()
print(f"Inspection sample: {len(sample):,} rows. Headline metrics use {metrics['clean_rows']:,} rows.")'''),
        ("md", """## Reuse the cleaning logic on a controlled edge case
The following three extra rows are **synthetic test cases**, made from one
real sample row: an exact duplicate, a missing customer ID and a cancellation.
They illustrate behavior only; they are never included in the project KPIs.
"""),
        ("code", '''columns = ["invoice", "stock_code", "description", "quantity", "invoice_date", "unit_price", "customer_id", "country"]
base = sample[columns].head(5).copy()
duplicate = base.iloc[[0]].copy()
anonymous = base.iloc[[1]].assign(customer_id=None)
cancelled = base.iloc[[2]].assign(invoice="C-DEMO", quantity=-1)
demonstration = pd.concat([base, duplicate, anonymous, cancelled], ignore_index=True)
clean_demo, audit_demo = clean_transactions(normalize_transactions(demonstration))
display(pd.DataFrame(audit_demo["steps"]))
assert len(clean_demo) == len(base)
print("Controlled cases behaved as expected; retained the five original eligible rows.")'''),
        ("md", """## Validate the full customer-level aggregation
Money is rounded to integer pence once per eligible line, then summed. Customer
value must conserve the same total when all customer histories are combined.
Frequency counts unique invoices, which can contain multiple product lines.
"""),
        ("code", '''customers = pd.read_csv(ROOT / "data/processed/customer_rfm.csv", dtype={"customer_id": str, "rfm_score": str})
customer_total_pence = int(np.rint(customers.monetary * 100).astype("int64").sum())
assert customer_total_pence == metrics["revenue_pence"]
assert customers.customer_id.is_unique
assert len(customers) == metrics["customers"]
display(pd.DataFrame({"Metric": ["Eligible lines", "Distinct invoices", "Customers", "Positive sales GBP"],
                      "Value": [metrics["clean_rows"], metrics["orders"], metrics["customers"], metrics["revenue_gbp"]]}))'''),
        ("md", """## Monthly business activity
The final month covers only 1–9 December 2011. It should not be compared with
a complete month as evidence of a business decline. Unique monthly customer
counts cannot be added to obtain all-time unique customers.
"""),
        ("code", '''monthly = pd.read_csv(ROOT / "data/processed/monthly_sales.csv")
trend = monthly.groupby("year_month").revenue.sum()
assert round(trend.sum(), 2) == metrics["revenue_gbp"]
ax = trend.plot(kind="bar", color=["#007F82"] * (len(trend)-1) + ["#BECBD9"], figsize=(12, 4))
ax.set(title="Positive customer sales by month (final month is partial)", ylabel="GBP", xlabel="Month")
plt.tight_layout()
plt.show()'''),
        ("md", """### Review points
- Raw rows, eligible product lines, invoices and customers are different units.
- No actual source date is replaced with the current date.
- Cleaning rules are assumptions and their effects are reported explicitly.
- Continue to **02_rfm_and_retention.ipynb** for scoring, segmentation and
  historical snapshots. Full definitions are in `docs/methodology.md`.
"""),
    ])
    rfm = notebook([
        ("md", """# 02 · RFM segmentation and customer inactivity
**Aditya Sharma | Customer Segmentation & Churn Analysis**

This notebook independently checks the customer scores against saved full-run
outputs, compares segments and explores sensitivity to the inactivity
threshold. It uses the complete customer population, not the sample of
transaction rows. The pipeline source contains the full aggregation logic.
"""),
        ("code", SETUP),
        ("code", '''customers = pd.read_csv(ROOT / "data/processed/customer_rfm.csv", dtype={"customer_id": str, "rfm_score": str},
                        parse_dates=["first_purchase_date", "last_purchase_date", "snapshot_date"])
display(customers.head(8))
snapshot = pd.Timestamp(metrics["snapshot_date"])
assert ((snapshot - customers.last_purchase_date).dt.days == customers.recency_days).all()
print(f"Complete customer population: {len(customers):,}.")'''),
        ("md", """## Score R, F and M without splitting ties
Recency is days since the last eligible purchase, frequency is unique
invoices and monetary is observed positive sales. Quintile boundaries are
continuous 20/40/60/80 percentiles. Equal values receive equal scores. A higher
R score means a **lower** recency; higher F/M mean more invoices/value.
"""),
        ("code", '''boundaries = []
for source, score, reverse in [("recency_days", "r_score", True), ("frequency", "f_score", False), ("monetary", "m_score", False)]:
    calculated, edges = score_quantiles(customers[source], reverse=reverse)
    assert np.array_equal(calculated.to_numpy(), customers[score].to_numpy())
    boundaries.append({"Metric": source, "20th": edges[0], "40th": edges[1], "60th": edges[2], "80th": edges[3]})
display(pd.DataFrame(boundaries))
print("All published R/F/M scores reproduce exactly.")'''),
        ("md", """## Apply ordered business rules
Lost: >180 days; At Risk segment: 91–180 days; then Champions: all scores >=4;
Loyal: F score >=4; New: <=30 days and one invoice; Needs Attention: everyone
else. The first matching rule wins. These are explainable groups, not an ML
clustering model. In the separate lifecycle field, At Risk means 61–90 days.
"""),
        ("code", '''r = customers.recency_days
recreated = np.select([r > 180, r > 90,
                      (customers.r_score >= 4) & (customers.f_score >= 4) & (customers.m_score >= 4),
                      customers.f_score >= 4, (r <= 30) & (customers.frequency == 1)],
                     ["Lost", "At Risk", "Champions", "Loyal", "New"], default="Needs Attention")
assert np.array_equal(recreated, customers.segment.to_numpy())
segments = pd.read_csv(ROOT / "data/processed/segment_summary.csv")
display(segments[["segment", "customers", "revenue", "customer_share", "revenue_share", "avg_monetary"]].round(4))
assert int(segments.customers.sum()) == len(customers)
assert round(segments.revenue.sum(), 2) == metrics["revenue_gbp"]'''),
        ("code", '''plot = segments.set_index("segment")[["customer_share", "revenue_share"]] * 100
ax = plot.plot.barh(color=["#A9BCD0", "#007F82"], figsize=(10, 5))
ax.set(title="Customer share versus share of historical positive sales", xlabel="Percent", ylabel="")
ax.legend(["Customer share", "Sales share"], frameon=False)
plt.tight_layout()
plt.show()'''),
        ("md", """## Churn is an inactivity rule
A customer is flagged when `recency_days > 90`: exactly 90 is not churned,
91 is flagged. This is not a verified permanent departure or predicted
probability. The threshold should be reviewed for the retailer's normal
purchase cycle.
"""),
        ("code", '''assert np.array_equal((customers.recency_days > 90).astype(int), customers.is_churned)
print(f"Inactive >90 days: {customers.is_churned.sum():,}/{len(customers):,} = {customers.is_churned.mean():.2%}")
sensitivity = pd.read_csv(ROOT / "data/processed/churn_sensitivity.csv")
display(sensitivity.assign(churn_pct=(sensitivity.churn_rate * 100).round(2)))
for row in sensitivity.itertuples():
    assert int((customers.recency_days > row.threshold_days).sum()) == row.churned_customers
print("All threshold counts independently reproduced.")'''),
        ("md", """## Historical snapshots and repeat-purchase cohorts
Each historical row uses only customers and purchases known by that time.
December 2011 is incomplete and excluded from the monthly historical and
cohort tables. Unobserved cohort periods are omitted, not set to zero.
Activity can rise after a customer returns, so cohort activity is not a
monotonic subscription survival curve.
"""),
        ("code", '''history = pd.read_csv(ROOT / "data/processed/historical_churn.csv", parse_dates=["as_of_date"])
cohorts = pd.read_csv(ROOT / "data/processed/cohort_retention.csv")
assert history.as_of_date.max() < snapshot
assert "2011-12" not in set(cohorts.period_month)
assert cohorts.retention_rate.between(0, 1).all()
display(history.tail(6))
matrix = cohorts.pivot(index="cohort_month", columns="period_number", values="retention_rate").iloc[:12, :12]
fig, ax = plt.subplots(figsize=(11, 5))
im = ax.imshow(matrix, aspect="auto", vmin=0, vmax=1, cmap="YlGnBu")
ax.set_xticks(range(matrix.shape[1]), [f"M{x}" for x in matrix.columns])
ax.set_yticks(range(matrix.shape[0]), matrix.index)
ax.set_title("Monthly purchase activity by first observed cohort")
fig.colorbar(im, ax=ax, label="Share purchasing in period")
plt.tight_layout()
plt.show()'''),
        ("md", """## From segments to decisions
Protect the experience of high-value frequent customers; test timely contact
with the 61–90-day lifecycle group; evaluate dormant 91–180-day customers for
small win-back experiments; and control acquisition/discount costs for
low-value inactive customers. Measure incremental purchases and margin
against a holdout group rather than treating reactivation counts as causal
proof. No campaign uplift or realized savings are claimed here.

Power BI source is in `powerbi/`. Business recommendations, limitations and
exact calculations are documented in `reports/business_insights.md` and
`docs/methodology.md`.
"""),
    ])
    return {"01_data_quality_and_sales.ipynb":clean, "02_rfm_and_retention.ipynb":rfm}


def execute_inprocess(nb):
    """Execute actual Python cells with rich output, without opening sockets.

    This is useful in restricted build hosts. Figures are captured from the
    real Matplotlib canvases; no cell output or execution result is invented.
    """
    import matplotlib
    matplotlib.use("Agg", force=True)
    import matplotlib.pyplot as plt
    from IPython.core.interactiveshell import InteractiveShell
    from IPython.utils.capture import capture_output
    from IPython.display import Image, display

    shell=InteractiveShell.instance()
    shell.reset(new_session=True)
    previous_show=plt.show

    def capture_figures(*args, **kwargs):
        for number in plt.get_fignums():
            figure=plt.figure(number)
            buffer=io.BytesIO()
            figure.savefig(buffer,format="png",dpi=110,bbox_inches="tight")
            display(Image(data=buffer.getvalue()))
            plt.close(figure)

    plt.show=capture_figures
    nb.metadata["execution"]={"engine":"IPython in-process shell", "figures":"Matplotlib Agg canvases"}
    count=0
    try:
        for cell in nb.cells:
            if cell.cell_type!="code":
                continue
            count+=1
            with capture_output() as captured:
                result=shell.run_cell(cell.source,store_history=True)
            if result.error_before_exec is not None:
                raise result.error_before_exec
            if result.error_in_exec is not None:
                raise result.error_in_exec
            cell.execution_count=count
            cell.outputs=[]
            for output in captured.outputs:
                cell.outputs.append(nbf.v4.new_output("display_data",data=output.data,metadata=output.metadata))
            if captured.stdout:
                cell.outputs.append(nbf.v4.new_output("stream",name="stdout",text=captured.stdout))
            if captured.stderr:
                cell.outputs.append(nbf.v4.new_output("stream",name="stderr",text=captured.stderr))
    finally:
        plt.show=previous_show
        plt.close("all")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executor",choices=["kernel","inprocess"],default="kernel",
                        help="inprocess executes with IPython when local kernel sockets are unavailable.")
    parser.add_argument("--transport", choices=["tcp", "ipc"], default="tcp",
                        help="Use ipc on Unix systems that do not expose local TCP interfaces.")
    args=parser.parse_args()
    directory=ROOT/"notebooks"
    directory.mkdir(exist_ok=True)
    for name,nb in build().items():
        path=directory/name
        if args.executor=="inprocess":
            execute_inprocess(nb)
        else:
            with tempfile.TemporaryDirectory(prefix="retail-notebook-") as temp:
                manager=KernelManager(kernel_name="python3",transport=args.transport,
                                      connection_file=str(Path(temp)/"kernel.json"))
                try:
                    NotebookClient(nb,km=manager,timeout=120,kernel_name="python3",
                                   resources={"metadata":{"path":str(directory)}}).execute()
                finally:
                    if manager.has_kernel:
                        manager.shutdown_kernel(now=True)
        nbf.validate(nb)
        nbf.write(nb,path)
        code_cells=sum(c.cell_type=="code" for c in nb.cells)
        print(f"Executed and validated {name}: {code_cells} code cells.")


if __name__=="__main__":
    main()
