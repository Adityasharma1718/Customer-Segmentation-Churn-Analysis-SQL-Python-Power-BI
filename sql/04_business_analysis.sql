/* Run after 03_rfm_segmentation.sql. All money is GBP; no exchange conversion. */
SET NOCOUNT ON;

-- 1. Customer-level snapshot headline KPIs.
SELECT COUNT_BIG(*) AS customers, SUM(monetary) AS gross_sales_gbp,
       SUM(is_churned) AS churned_customers,
       AVG(CONVERT(float, is_churned)) AS churn_rate,
       AVG(monetary) AS average_customer_value_gbp,
       AVG(CONVERT(float, frequency)) AS average_orders_per_customer,
       MAX(snapshot_date) AS snapshot_date
FROM retail.CustomerRfm;

-- 2. Segment shares: divide customer metrics by customers and sales by sales.
SELECT segment, COUNT_BIG(*) AS customers, SUM(monetary) AS revenue,
       1.0 * COUNT_BIG(*) / SUM(COUNT_BIG(*)) OVER () AS customer_share,
       SUM(monetary) / NULLIF(SUM(SUM(monetary)) OVER (), 0) AS revenue_share,
       SUM(is_churned) AS churned_customers,
       AVG(CONVERT(float, is_churned)) AS churn_rate,
       AVG(CONVERT(float, recency_days)) AS avg_recency,
       AVG(CONVERT(float, frequency)) AS avg_frequency,
       AVG(monetary) AS avg_monetary
FROM retail.CustomerRfm
GROUP BY segment
ORDER BY revenue DESC;

-- 3. Purchases by transaction country/month. Latest customer country is a different
-- attribution rule, so this is deliberately sourced from CleanTransactions.
SELECT CONVERT(char(7), invoice_date, 126) AS year_month, country,
       CONVERT(decimal(20,2), SUM(revenue_pence) / 100.0) AS revenue,
       COUNT(DISTINCT invoice) AS orders,
       COUNT(DISTINCT customer_id) AS active_customers
FROM retail.CleanTransactions
GROUP BY CONVERT(char(7), invoice_date, 126), country
ORDER BY year_month, country;

-- 4. Sensitivity: 90 days is a business rule, not a fact supplied by the dataset.
SELECT thresholds.threshold_days,
       SUM(CASE WHEN customers.recency_days > thresholds.threshold_days THEN 1 ELSE 0 END) AS churned_customers,
       COUNT_BIG(*) AS total_customers,
       AVG(CASE WHEN customers.recency_days > thresholds.threshold_days THEN 1.0 ELSE 0.0 END) AS churn_rate
FROM retail.CustomerRfm customers
CROSS JOIN (VALUES (30), (60), (90), (120), (180)) thresholds(threshold_days)
GROUP BY thresholds.threshold_days
ORDER BY thresholds.threshold_days;

-- 5. Prioritization queue: historical positive sales is not recoverable revenue.
SELECT TOP (100) customer_id, country, segment, lifecycle_status,
       recency_days, frequency, monetary AS historical_gross_sales_gbp,
       r_score, f_score, m_score
FROM retail.CustomerRfm
WHERE recency_days > 60
ORDER BY monetary DESC, customer_id;

-- 6. Historical month-end inactivity: only customers/purchases observed before
-- the cut-off enter each denominator; final incomplete calendar month is excluded.
DECLARE @SourceSnapshot date = (SELECT snapshot_date FROM retail.AnalysisConfig);
DECLARE @FirstMonth date =
    (SELECT DATEFROMPARTS(YEAR(MIN(invoice_date)), MONTH(MIN(invoice_date)), 1)
     FROM retail.CleanTransactions);
;WITH Months AS
(
    SELECT @FirstMonth AS month_start
    UNION ALL
    SELECT DATEADD(month, 1, month_start) FROM Months
    WHERE DATEADD(month, 1, month_start) < DATEFROMPARTS(YEAR(@SourceSnapshot), MONTH(@SourceSnapshot), 1)
), Snapshots AS
(
    SELECT month_start, DATEADD(month, 1, month_start) AS as_of_date
    FROM Months
    WHERE DATEADD(month, 1, month_start) <= @SourceSnapshot
), ObservedCustomers AS
(
    SELECT snapshots.month_start, snapshots.as_of_date, purchases.customer_id,
           MAX(purchases.invoice_date) AS last_purchase
    FROM Snapshots snapshots
    INNER JOIN retail.CleanTransactions purchases ON purchases.invoice_date < snapshots.as_of_date
    GROUP BY snapshots.month_start, snapshots.as_of_date, purchases.customer_id
)
SELECT CONVERT(char(7), month_start, 126) AS year_month, as_of_date,
       COUNT_BIG(*) AS total_customers,
       SUM(CASE WHEN DATEDIFF(day, last_purchase, as_of_date) > 90 THEN 1 ELSE 0 END) AS churned_customers,
       AVG(CASE WHEN DATEDIFF(day, last_purchase, as_of_date) > 90 THEN 1.0 ELSE 0.0 END) AS churn_rate
FROM ObservedCustomers
GROUP BY month_start, as_of_date
ORDER BY month_start
OPTION (MAXRECURSION 1000);

