/*
  Fails on violations instead of silently emitting an attractive dashboard.
  These checks are intended to be executed in SQL Server after scripts 01-03.
  The repository's build environment has not executed this T-SQL on SQL Server.
*/
SET NOCOUNT ON;

IF OBJECT_ID(N'retail.CustomerRfm', N'U') IS NULL
    THROW 50010, 'Run SQL scripts 01-03 first.', 1;

IF (SELECT SUM(row_count) FROM retail.CleaningAudit)
   <> (SELECT COUNT_BIG(*) FROM retail.RawTransactions)
    THROW 50011, 'Audit dispositions do not reconcile to imported rows.', 1;

IF EXISTS (SELECT 1 FROM retail.CleanTransactions
           WHERE customer_id IS NULL OR invoice_date IS NULL OR invoice IS NULL
              OR quantity <= 0 OR unit_price <= 0 OR UPPER(LEFT(invoice, 1)) = N'C')
    THROW 50012, 'An ineligible purchase survived cleaning.', 1;

IF EXISTS
(
    SELECT 1 FROM retail.CleanTransactions
    GROUP BY invoice, stock_code, description, quantity, invoice_date,
             unit_price, customer_id, country
    HAVING COUNT_BIG(*) > 1
)
    THROW 50013, 'An exact business-column duplicate survived cleaning.', 1;

IF (SELECT COUNT_BIG(*) FROM retail.CustomerRfm)
   <> (SELECT COUNT(DISTINCT customer_id) FROM retail.CleanTransactions)
    THROW 50014, 'The customer snapshot does not contain exactly one row per customer.', 1;

IF (SELECT SUM(monetary_pence) FROM retail.CustomerRfm)
   <> (SELECT SUM(revenue_pence) FROM retail.CleanTransactions)
    THROW 50015, 'Customer monetary totals do not reconcile to purchase-line pennies.', 1;

IF EXISTS (SELECT 1 FROM retail.CustomerRfm
           WHERE r_score NOT BETWEEN 1 AND 5 OR f_score NOT BETWEEN 1 AND 5
              OR m_score NOT BETWEEN 1 AND 5 OR frequency < 1 OR recency_days < 1
              OR is_churned <> CASE WHEN recency_days > 90 THEN 1 ELSE 0 END)
    THROW 50016, 'Invalid RFM score, count, recency, or 90-day churn boundary.', 1;

IF EXISTS
(
    SELECT 1 FROM retail.CustomerRfm customers
    CROSS APPLY
    (
        SELECT COUNT(DISTINCT invoice) AS expected_frequency
        FROM retail.CleanTransactions purchases
        WHERE purchases.customer_id = customers.customer_id
    ) expected
    WHERE customers.frequency <> expected.expected_frequency
)
    THROW 50017, 'Frequency must count distinct invoices, not purchased lines.', 1;

SELECT N'PASS: SQL consistency checks' AS check_result;
-- Compare these exact integers with reports/metrics.json after execution.
SELECT COUNT_BIG(*) AS customers, SUM(is_churned) AS churned_customers,
       SUM(monetary_pence) AS gross_sales_pence, MAX(snapshot_date) AS snapshot_date
FROM retail.CustomerRfm;

