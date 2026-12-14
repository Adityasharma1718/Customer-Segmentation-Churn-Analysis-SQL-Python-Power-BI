"""Business-rule tests; run with python -m unittest discover -s tests -v."""

import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from retail_analytics.pipeline import (
    build_customer_rfm, clean_transactions, cohort_retention,
    historical_churn, normalize_transactions, score_quantiles, summarize_segments,
)


def rows(records):
    """A valid source row with explicit override fields for each edge case."""
    base = {"invoice": "1000", "stock_code": "A", "description": "Gift", "quantity": 2,
            "invoice_date": "2011-01-01", "unit_price": 2.50,
            "customer_id": "1", "country": "United Kingdom"}
    return normalize_transactions(pd.DataFrame([{**base, **record} for record in records]))


class CleaningTests(unittest.TestCase):
    def test_exclusions_are_exclusive_and_reconcile(self):
        raw = rows([
            {}, {}, {"invoice":"C1001"}, {"invoice":"1002", "quantity":-1},
            {"invoice":"1003", "unit_price":0}, {"invoice":"1004", "customer_id":None},
            {"invoice":"1005", "invoice_date":"invalid"}, {"invoice":None},
        ])
        clean, quality = clean_transactions(raw)
        self.assertEqual(len(clean), 1)
        self.assertEqual(quality["raw_rows"], 8)
        self.assertTrue(quality["reconciles"])
        self.assertEqual(sum(s["removed"] for s in quality["steps"]), 7)
        self.assertEqual(int(clean["revenue_pence"].sum()), 500)

    def test_duplicate_compares_business_columns_not_source_key(self):
        raw = rows([{}, {}, {"description":"Different gift"}])
        clean, quality = clean_transactions(raw)
        self.assertEqual(quality["steps"][0]["removed"], 1)
        self.assertEqual(len(clean), 2)

    def test_currency_rounds_once_to_even_pence(self):
        raw = rows([{"quantity":1, "unit_price":0.025}, {"invoice":"1001", "quantity":1,"unit_price":0.125}])
        clean, _ = clean_transactions(raw)
        self.assertEqual(clean["revenue_pence"].tolist(), [2,12])

    def test_identifiers_preserve_codes_and_trim_excel_suffix(self):
        raw = rows([{"invoice":1234.0,"stock_code":"AB12","customer_id":12345.0}])
        self.assertEqual(raw.iloc[0]["customer_id"], "12345")
        self.assertEqual(raw.iloc[0]["invoice"], "1234")
        self.assertEqual(raw.iloc[0]["stock_code"], "AB12")


class CustomerTests(unittest.TestCase):
    def test_exact_90_day_boundary(self):
        snapshot = pd.Timestamp("2011-12-10")
        raw = rows([
            {"invoice":"1","customer_id":"a","invoice_date":snapshot-pd.Timedelta(days=90)},
            {"invoice":"2","customer_id":"b","invoice_date":snapshot-pd.Timedelta(days=91)},
        ])
        clean, _ = clean_transactions(raw)
        customers, _ = build_customer_rfm(clean, snapshot)
        indexed = customers.set_index("customer_id")
        self.assertEqual(indexed.loc["a","is_churned"], 0)
        self.assertEqual(indexed.loc["b","is_churned"], 1)
        self.assertEqual(indexed.loc["a","lifecycle_status"], "At Risk")

    def test_frequency_is_unique_invoices_and_revenue_conserved(self):
        raw = rows([{}, {"stock_code":"B"}, {"invoice":"1001"}])
        clean, _ = clean_transactions(raw)
        customers, _ = build_customer_rfm(clean, pd.Timestamp("2011-01-02"))
        self.assertEqual(customers.iloc[0]["frequency"], 2)
        self.assertEqual(customers.iloc[0]["monetary"], 15.0)
        self.assertEqual(round(summarize_segments(customers)["revenue"].sum()*100),
                         int(clean["revenue_pence"].sum()))

    def test_country_uses_last_observed_purchase_with_source_tie_break(self):
        raw = rows([{"country":"France"}, {"invoice":"1001","country":"Germany"}])
        clean, _ = clean_transactions(raw)
        customers, _ = build_customer_rfm(clean, pd.Timestamp("2011-01-02"))
        self.assertEqual(customers.iloc[0]["country"], "Germany")

    def test_snapshot_cannot_include_future_transactions(self):
        clean, _ = clean_transactions(rows([{}]))
        with self.assertRaises(ValueError):
            build_customer_rfm(clean, pd.Timestamp("2011-01-01"))

    def test_tied_values_get_identical_scores(self):
        values = pd.Series([1,1,1,1,1,2,2,2,5,9])
        scores, _ = score_quantiles(values)
        self.assertEqual(scores[values.eq(1)].nunique(), 1)
        self.assertEqual(scores[values.eq(2)].nunique(), 1)
        self.assertTrue(scores.between(1,5).all())
        reverse, _ = score_quantiles(values, reverse=True)
        np.testing.assert_array_equal(reverse, 6-scores)


class TemporalTests(unittest.TestCase):
    def test_historical_snapshot_has_no_future_customer_leakage(self):
        raw = rows([
            {"invoice":"1","customer_id":"old","invoice_date":"2011-01-01"},
            {"invoice":"2","customer_id":"future","invoice_date":"2011-05-01"},
        ])
        clean, _ = clean_transactions(raw)
        history = historical_churn(clean, pd.Timestamp("2011-05-15"))
        self.assertEqual(history["year_month"].max(), "2011-04")
        self.assertTrue(history["total_customers"].eq(1).all())
        self.assertEqual(history.iloc[-1]["churned_customers"], 1)

    def test_cohort_missing_activity_zero_unobserved_omitted(self):
        raw = rows([
            {"invoice":"1","customer_id":"a","invoice_date":"2011-01-01"},
            {"invoice":"2","customer_id":"a","invoice_date":"2011-03-01"},
            {"invoice":"3","customer_id":"b","invoice_date":"2011-03-01"},
        ])
        clean, _ = clean_transactions(raw)
        cohorts = cohort_retention(clean, pd.Timestamp("2011-04-15"))
        self.assertEqual(cohorts["period_month"].max(), "2011-03")
        jan = cohorts[cohorts["cohort_month"].eq("2011-01")].set_index("period_number")
        self.assertEqual(jan.loc[0,"retention_rate"], 1)
        self.assertEqual(jan.loc[1,"retention_rate"], 0)
        self.assertEqual(jan.loc[2,"retention_rate"], 1)
        self.assertTrue(cohorts["retention_rate"].between(0,1).all())


if __name__ == "__main__":
    unittest.main()
