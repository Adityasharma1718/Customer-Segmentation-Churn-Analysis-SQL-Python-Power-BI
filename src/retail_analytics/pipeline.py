"""Auditable analysis of UCI Online Retail II.

All monetary aggregation uses integer pence. Revenue means positive identified
customer sales after the documented exclusions; returns are not netted off.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

BUSINESS_COLUMNS = [
    "invoice", "stock_code", "description", "quantity", "invoice_date",
    "unit_price", "customer_id", "country",
]
SEGMENTS = ["Champions", "Loyal", "New", "Needs Attention", "At Risk", "Lost"]
QUANTILES = np.array([0.2, 0.4, 0.6, 0.8])


def _identifier(series: pd.Series) -> pd.Series:
    """Keep identifiers as text, removing Excel's spurious integer .0 suffix."""
    return (series.astype("string").str.strip()
            .str.replace(r"^(\d+)\.0$", r"\1", regex=True).replace("", pd.NA))


def normalize_transactions(frame: pd.DataFrame) -> pd.DataFrame:
    """Normalize UCI headers/types without filling absent customer identifiers."""
    aliases = {
        "invoice": "invoice", "invoiceno": "invoice",
        "stockcode": "stock_code", "description": "description",
        "quantity": "quantity", "invoicedate": "invoice_date",
        "price": "unit_price", "unitprice": "unit_price",
        "customerid": "customer_id", "country": "country",
    }
    rename = {}
    for column in frame.columns:
        key = str(column).lower().replace(" ", "").replace("_", "")
        if key in aliases:
            rename[column] = aliases[key]
    out = frame.rename(columns=rename).copy()
    missing = sorted(set(BUSINESS_COLUMNS) - set(out.columns))
    if missing:
        raise ValueError(f"Required columns are missing: {missing}")
    out = out[BUSINESS_COLUMNS].copy()
    out.insert(0, "source_row_id", np.arange(1, len(out) + 1, dtype=np.int64))
    for column in ["invoice", "stock_code", "customer_id"]:
        out[column] = _identifier(out[column])
    for column in ["description", "country"]:
        out[column] = out[column].astype("string").str.strip().replace("", pd.NA)
    for column in ["quantity", "unit_price"]:
        out[column] = pd.to_numeric(out[column], errors="coerce")
        out.loc[~np.isfinite(out[column]), column] = np.nan
    # Workbook dates are Excel datetime cells. For user-supplied frames, ISO
    # strings are accepted; ambiguous day/month strings should be fixed upstream.
    out["invoice_date"] = pd.to_datetime(out["invoice_date"], errors="coerce")
    return out


def read_workbook(path: str | Path) -> tuple[pd.DataFrame, dict[str, int]]:
    """Read both UCI sheets, retaining their original row order."""
    sheets = pd.read_excel(path, sheet_name=None, engine="openpyxl")
    if len(sheets) != 2:
        raise ValueError(f"Expected both UCI workbook sheets; found {len(sheets)}.")
    counts = {str(name): int(len(frame)) for name, frame in sheets.items()}
    return normalize_transactions(pd.concat(sheets.values(), ignore_index=True)), counts


def clean_transactions(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Sequential, exclusive exclusions reconcile exactly to source row count.

    Exact duplicates mean equality across all eight normalized business fields.
    A source-row key is intentionally excluded from that comparison.
    """
    quality: dict[str, Any] = {"raw_rows": int(len(raw)), "steps": []}
    work = raw.copy()

    def reject(reason: str, bad: pd.Series) -> None:
        nonlocal work
        before = len(work)
        work = work.loc[~bad].copy()
        quality["steps"].append({"reason": reason, "removed": int(before-len(work)),
                                 "remaining": int(len(work))})

    reject("exact_duplicate", work.duplicated(BUSINESS_COLUMNS, keep="first"))
    reject("missing_customer_id", work["customer_id"].isna())
    reject("invalid_or_missing_invoice_date", work["invoice_date"].isna())
    reject("missing_invoice", work["invoice"].isna())
    reject("cancellation_invoice", work["invoice"].str.upper().str.startswith("C", na=False))
    reject("nonpositive_or_invalid_quantity", work["quantity"].isna() | work["quantity"].le(0))
    reject("nonpositive_or_invalid_unit_price", work["unit_price"].isna() | work["unit_price"].le(0))
    work["country"] = work["country"].fillna("Unknown")
    # Round each eligible line once, using half-to-even rounding. Thereafter all
    # totals are exact integer-pence sums rather than floating point accumulations.
    pennies = np.rint(work["quantity"].to_numpy() * work["unit_price"].to_numpy() * 100)
    if (np.abs(pennies) >= np.iinfo(np.int64).max).any():
        raise ValueError("A line value exceeds the supported integer-pence range.")
    work["revenue_pence"] = pennies.astype(np.int64)
    work["revenue"] = work["revenue_pence"] / 100
    quality["clean_rows"] = int(len(work))
    quality["excluded_rows"] = int(len(raw)-len(work))
    quality["reconciles"] = bool(sum(s["removed"] for s in quality["steps"]) + len(work) == len(raw))
    quality["revenue_definition"] = "Positive identified-customer sales; excludes cancellations/returns; not net revenue."
    quality["duplicate_definition"] = "Exact duplicates across all eight normalized business columns, ignoring source_row_id."
    quality["rounding"] = "Round each quantity * unit_price * 100 to nearest integer (ties to even), then sum integer pence."
    return work, quality


def score_quantiles(values: pd.Series, *, reverse: bool = False) -> tuple[pd.Series, list[float]]:
    """Tie-preserving quintile scores; ties can produce uneven segment sizes."""
    if values.empty or values.isna().any():
        raise ValueError("Scores require nonempty, nonmissing numeric values.")
    edges = np.quantile(values.to_numpy(dtype=float), QUANTILES, method="linear")
    scores = np.searchsorted(edges, values.to_numpy(dtype=float), side="left") + 1
    if reverse:
        scores = 6 - scores
    return pd.Series(scores, index=values.index, dtype="int64"), edges.tolist()


def build_customer_rfm(clean: pd.DataFrame, snapshot_date: pd.Timestamp, *, churn_days: int = 90
                       ) -> tuple[pd.DataFrame, dict[str, Any]]:
    """One row per customer, using observed purchase history before snapshot."""
    snapshot = pd.Timestamp(snapshot_date).normalize()
    if clean.empty:
        raise ValueError("No eligible transactions remain after cleaning.")
    if clean["invoice_date"].max() >= snapshot:
        raise ValueError("Snapshot must be after every included transaction.")
    grouped = clean.groupby("customer_id", sort=True)
    customers = grouped.agg(
        first_purchase_date=("invoice_date", "min"),
        last_purchase_date=("invoice_date", "max"),
        frequency=("invoice", "nunique"),
        monetary_pence=("revenue_pence", "sum"),
    ).reset_index()
    latest = (clean.sort_values(["invoice_date", "source_row_id"], kind="stable")
              .drop_duplicates("customer_id", keep="last")[["customer_id", "country"]])
    customers = customers.merge(latest, on="customer_id", validate="one_to_one")
    customers["recency_days"] = (snapshot-customers["last_purchase_date"].dt.normalize()).dt.days
    customers["tenure_days"] = (snapshot-customers["first_purchase_date"].dt.normalize()).dt.days
    customers["monetary"] = customers["monetary_pence"] / 100
    boundaries: dict[str, Any] = {}
    for column, score, reverse in [("recency_days", "r_score", True), ("frequency", "f_score", False),
                                    ("monetary", "m_score", False)]:
        customers[score], edges = score_quantiles(customers[column], reverse=reverse)
        boundaries[score] = {"source": column, "quantiles": QUANTILES.tolist(),
                             "edges": edges, "reverse": reverse}
    customers["rfm_score"] = (customers["r_score"].astype(str)
                             + customers["f_score"].astype(str) + customers["m_score"].astype(str))
    r, f, m = customers["r_score"], customers["f_score"], customers["m_score"]
    recency = customers["recency_days"]
    customers["segment"] = np.select(
        [recency.gt(180), recency.gt(churn_days),
         r.ge(4) & f.ge(4) & m.ge(4), f.ge(4),
         recency.le(30) & customers["frequency"].eq(1)],
        ["Lost", "At Risk", "Champions", "Loyal", "New"], default="Needs Attention")
    customers["is_churned"] = recency.gt(churn_days).astype("int64")
    customers["lifecycle_status"] = np.select(
        [recency.gt(churn_days), recency.gt(60)], ["Churned", "At Risk"], default="Active")
    customers["snapshot_date"] = snapshot
    for column in ["first_purchase_date", "last_purchase_date"]:
        customers[column] = customers[column].dt.normalize()
    columns = ["customer_id", "country", "first_purchase_date", "last_purchase_date", "recency_days",
               "frequency", "monetary", "tenure_days", "r_score", "f_score", "m_score", "rfm_score",
               "segment", "is_churned", "lifecycle_status", "snapshot_date"]
    return customers[columns].sort_values("customer_id").reset_index(drop=True), boundaries


def summarize_segments(customers: pd.DataFrame) -> pd.DataFrame:
    tmp = customers.assign(monetary_pence=np.rint(customers["monetary"]*100).astype("int64"))
    result = tmp.groupby("segment").agg(
        customers=("customer_id", "size"), revenue_pence=("monetary_pence", "sum"),
        churned_customers=("is_churned", "sum"), avg_recency=("recency_days", "mean"),
        avg_frequency=("frequency", "mean"), avg_monetary=("monetary", "mean"),
    ).reindex(SEGMENTS).fillna(0).reset_index()
    result["customers"] = result["customers"].astype("int64")
    result["churned_customers"] = result["churned_customers"].astype("int64")
    result["revenue"] = result.pop("revenue_pence") / 100
    result["customer_share"] = result["customers"] / len(customers)
    total = result["revenue"].sum()
    result["revenue_share"] = result["revenue"] / total if total else 0.0
    result["churn_rate"] = (result["churned_customers"] / result["customers"].replace(0,np.nan)).fillna(0)
    return result[["segment", "customers", "revenue", "customer_share", "revenue_share",
                   "churned_customers", "churn_rate", "avg_recency", "avg_frequency", "avg_monetary"]]


def monthly_sales(clean: pd.DataFrame) -> pd.DataFrame:
    frame = clean.assign(year_month=clean["invoice_date"].dt.to_period("M").astype(str))
    out = frame.groupby(["year_month", "country"], sort=True).agg(
        revenue_pence=("revenue_pence", "sum"), orders=("invoice", "nunique"),
        active_customers=("customer_id", "nunique")).reset_index()
    out["revenue"] = out.pop("revenue_pence") / 100
    return out[["year_month", "country", "revenue", "orders", "active_customers"]]


def churn_sensitivity(customers: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame([{"threshold_days": threshold,
                          "churned_customers": int(customers["recency_days"].gt(threshold).sum()),
                          "total_customers": int(len(customers)),
                          "churn_rate": float(customers["recency_days"].gt(threshold).mean())}
                         for threshold in [30, 60, 90, 120, 180]])


def historical_churn(clean: pd.DataFrame, observed_through: pd.Timestamp, *, churn_days: int = 90
                     ) -> pd.DataFrame:
    """Month-end snapshots using only purchases known by that month's end.

    The incomplete final month is excluded. Churn uses the date immediately after
    each completed month as its as-of date; a known customer is churned when their
    last purchase date is more than churn_days before that date.
    """
    observed = pd.Timestamp(observed_through).normalize()
    last_period = observed.to_period("M")
    if observed < last_period.end_time.normalize():
        last_period -= 1
    start_period = clean["invoice_date"].min().to_period("M")
    rows = []
    for month in pd.period_range(start_period, last_period, freq="M"):
        as_of = (month+1).start_time
        past = clean.loc[clean["invoice_date"].lt(as_of)]
        last = past.groupby("customer_id")["invoice_date"].max().dt.normalize()
        recency = (as_of-last).dt.days
        rows.append({"year_month": str(month), "as_of_date": as_of,
                     "total_customers": int(len(last)),
                     "churned_customers": int(recency.gt(churn_days).sum()),
                     "churn_rate": float(recency.gt(churn_days).mean()), "threshold_days": churn_days})
    return pd.DataFrame(rows, columns=["year_month", "as_of_date", "total_customers", "churned_customers",
                                      "churn_rate", "threshold_days"])


def cohort_retention(clean: pd.DataFrame, observed_through: pd.Timestamp) -> pd.DataFrame:
    """Observed acquisition-month cohorts; absent activity is zero, unobserved is omitted.

    This is repeat purchase activity, not subscription survival. Acquisition is
    first observed eligible purchase; pre-dataset customer history is unknown.
    """
    monthly = clean[["customer_id", "invoice_date"]].copy()
    monthly["period"] = monthly["invoice_date"].dt.to_period("M")
    monthly = monthly[["customer_id", "period"]].drop_duplicates()
    first = monthly.groupby("customer_id")["period"].min()
    monthly = monthly.join(first.rename("cohort"), on="customer_id")
    observed = pd.Timestamp(observed_through).normalize()
    last_period = observed.to_period("M")
    if observed < last_period.end_time.normalize():
        last_period -= 1
    counts = monthly.groupby(["cohort", "period"])["customer_id"].nunique()
    sizes = first.value_counts()
    rows = []
    for cohort in sorted(first.unique()):
        if cohort > last_period:
            continue
        for month in pd.period_range(cohort, last_period, freq="M"):
            count = int(counts.get((cohort, month), 0))
            size = int(sizes[cohort])
            rows.append({"cohort_month": str(cohort), "period_number": month.ordinal-cohort.ordinal,
                         "active_customers": count, "cohort_size": size,
                         "retention_rate": count/size, "period_month": str(month)})
    return pd.DataFrame(rows, columns=["cohort_month", "period_number", "active_customers", "cohort_size",
                                      "retention_rate", "period_month"])


def country_summary(customers: pd.DataFrame) -> pd.DataFrame:
    frame = customers.assign(monetary_pence=np.rint(customers["monetary"]*100).astype("int64"))
    out = frame.groupby("country").agg(customers=("customer_id", "size"),
        revenue_pence=("monetary_pence", "sum"), churned_customers=("is_churned", "sum")).reset_index()
    out["revenue"] = out.pop("revenue_pence")/100
    out["churn_rate"] = out["churned_customers"]/out["customers"]
    return out[["country", "customers", "revenue", "churned_customers", "churn_rate"]].sort_values(
        "revenue", ascending=False).reset_index(drop=True)


def export_sql_staging(raw: pd.DataFrame, path: Path) -> None:
    """Write deterministic source-row keys and ISO dates for SQL Server import."""
    frame = raw.copy()
    for column in ["invoice", "stock_code", "description", "customer_id", "country"]:
        frame[column] = frame[column].str.replace(r"[\r\n]+", " ", regex=True)
    frame.to_csv(path, index=False, date_format="%Y-%m-%dT%H:%M:%S", lineterminator="\n")


def _write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def run_pipeline(input_path: str | Path, project_root: str | Path, *, export_sql: bool = False,
                 export_cleaned: bool = False) -> dict[str, Any]:
    """Execute the complete deterministic analysis and save inspectable outputs."""
    input_path, root = Path(input_path), Path(project_root)
    processed, reports = root/"data"/"processed", root/"reports"
    processed.mkdir(parents=True, exist_ok=True)
    reports.mkdir(parents=True, exist_ok=True)
    print(f"Reading both workbook sheets: {input_path}", flush=True)
    raw, sheet_counts = read_workbook(input_path)
    print(f"Read {len(raw):,} rows; cleaning and calculating RFM...", flush=True)
    valid_dates = raw["invoice_date"].dropna()
    if valid_dates.empty:
        raise ValueError("No valid transaction dates; a snapshot cannot be defined.")
    observed_through = valid_dates.max().normalize()
    snapshot = observed_through + pd.Timedelta(days=1)
    clean, quality = clean_transactions(raw)
    quality["sheets"] = sheet_counts
    quality["distinct_identified_customers_before_cleaning"] = int(raw["customer_id"].nunique())
    quality["retained_customers"] = int(clean["customer_id"].nunique())
    quality["input_sha256"] = hashlib.sha256(input_path.read_bytes()).hexdigest()
    customers, boundaries = build_customer_rfm(clean, snapshot)
    tables = {
        "customer_rfm": customers,
        "monthly_sales": monthly_sales(clean),
        "segment_summary": summarize_segments(customers),
        "churn_sensitivity": churn_sensitivity(customers),
        "historical_churn": historical_churn(clean, observed_through),
        "cohort_retention": cohort_retention(clean, observed_through),
        "country_summary": country_summary(customers),
    }
    for name, table in tables.items():
        table.to_csv(processed/f"{name}.csv", index=False, date_format="%Y-%m-%d", float_format="%.6f")
    sample = clean.sample(n=min(1000,len(clean)), random_state=42).sort_values("source_row_id")
    sample.to_csv(processed/"sales_sample.csv", index=False, date_format="%Y-%m-%dT%H:%M:%S")
    if export_sql:
        export_sql_staging(raw, root/"data"/"raw"/"retail_staging.csv")
    if export_cleaned:
        clean.to_csv(processed/"clean_transactions.csv.gz", index=False, compression="gzip",
                     date_format="%Y-%m-%dT%H:%M:%S")
    revenue_pence = int(clean["revenue_pence"].sum())
    rfm_pence = int(np.rint(customers["monetary"]*100).astype("int64").sum())
    if revenue_pence != rfm_pence:
        raise AssertionError("Customer totals do not reconcile to clean transaction totals.")
    churned = int(customers["is_churned"].sum())
    metrics = {
        "dataset": "UCI Online Retail II", "dataset_doi": "10.24432/C5CG6D",
        "raw_rows": int(len(raw)), "clean_rows": int(len(clean)),
        "excluded_rows": int(len(raw)-len(clean)), "customers": int(len(customers)),
        "orders": int(clean["invoice"].nunique()),
        "revenue_gbp": revenue_pence/100, "revenue_pence": revenue_pence,
        "average_customer_value_gbp": revenue_pence/100/len(customers),
        "average_order_value_gbp": revenue_pence/100/clean["invoice"].nunique(),
        "churned_customers": churned, "active_customers_at_90_days": len(customers)-churned,
        "churn_rate": churned/len(customers), "churn_threshold_days": 90,
        "churn_operator": ">", "snapshot_date": snapshot.strftime("%Y-%m-%d"),
        "data_start_date": valid_dates.min().strftime("%Y-%m-%d"),
        "data_end_date": observed_through.strftime("%Y-%m-%d"),
        "countries_transaction_basis": int(clean["country"].nunique()),
        "countries_customer_latest_basis": int(customers["country"].nunique()),
        "currency": "GBP", "revenue_basis": "Positive identified-customer sales (not net of returns)",
        "segments": tables["segment_summary"].to_dict("records"),
        "validation": {"exclusions_reconcile": quality["reconciles"],
                       "revenue_conserved_customer_vs_transactions": revenue_pence == rfm_pence,
                       "unique_customer_rows": bool(customers["customer_id"].is_unique),
                       "cohort_final_partial_month_excluded": True,
                       "historical_churn_uses_as_of_history": True},
    }
    _write_json(reports/"metrics.json", metrics)
    _write_json(reports/"data_quality.json", quality)
    _write_json(reports/"score_boundaries.json", boundaries)
    print(f"Finished: {len(customers):,} customers; £{revenue_pence/100:,.2f} positive sales; "
          f"{churned/len(customers):.2%} inactive >90 days at {snapshot.date()}.", flush=True)
    return metrics
