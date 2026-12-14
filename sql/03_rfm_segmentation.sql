/*
  Snapshot = day after maximum valid source transaction date.
  Churn = recency_days > 90, not >= 90. This is an inactivity proxy, not an
  observed subscription cancellation or a predictive machine-learning model.
  Identical metric values receive identical scores; segment sizes need not match.
*/
SET NOCOUNT ON;
SET XACT_ABORT ON;
IF OBJECT_ID(N'retail.CleanTransactions', N'U') IS NULL
    THROW 50006, 'Run 02_clean_and_audit.sql first.', 1;

DECLARE @SnapshotDate date = (SELECT snapshot_date FROM retail.AnalysisConfig);

DROP TABLE IF EXISTS #RfmBase;
;WITH CustomerTotals AS
(
    SELECT customer_id,
           CONVERT(date, MIN(invoice_date)) AS first_purchase_date,
           CONVERT(date, MAX(invoice_date)) AS last_purchase_date,
           DATEDIFF(day, MAX(invoice_date), @SnapshotDate) AS recency_days,
           COUNT(DISTINCT invoice) AS frequency,
           SUM(revenue_pence) AS monetary_pence,
           CONVERT(decimal(20,2), SUM(revenue_pence) / 100.0) AS monetary,
           DATEDIFF(day, MIN(invoice_date), @SnapshotDate) AS tenure_days
    FROM retail.CleanTransactions
    GROUP BY customer_id
), CountryRank AS
(
    SELECT customer_id, country,
           ROW_NUMBER() OVER
           (PARTITION BY customer_id ORDER BY invoice_date DESC, source_row_id DESC) AS rn
    FROM retail.CleanTransactions
)
SELECT totals.*, location.country
INTO #RfmBase
FROM CustomerTotals totals
INNER JOIN CountryRank location ON totals.customer_id = location.customer_id AND location.rn = 1;

/* PERCENTILE_CONT linearly interpolates, matching numpy.quantile(method='linear'). */
DROP TABLE IF EXISTS #Thresholds;
;WITH R AS
(
    SELECT DISTINCT
        PERCENTILE_CONT(0.2) WITHIN GROUP (ORDER BY recency_days) OVER () AS r20,
        PERCENTILE_CONT(0.4) WITHIN GROUP (ORDER BY recency_days) OVER () AS r40,
        PERCENTILE_CONT(0.6) WITHIN GROUP (ORDER BY recency_days) OVER () AS r60,
        PERCENTILE_CONT(0.8) WITHIN GROUP (ORDER BY recency_days) OVER () AS r80
    FROM #RfmBase
), F AS
(
    SELECT DISTINCT
        PERCENTILE_CONT(0.2) WITHIN GROUP (ORDER BY frequency) OVER () AS f20,
        PERCENTILE_CONT(0.4) WITHIN GROUP (ORDER BY frequency) OVER () AS f40,
        PERCENTILE_CONT(0.6) WITHIN GROUP (ORDER BY frequency) OVER () AS f60,
        PERCENTILE_CONT(0.8) WITHIN GROUP (ORDER BY frequency) OVER () AS f80
    FROM #RfmBase
), M AS
(
    SELECT DISTINCT
        PERCENTILE_CONT(0.2) WITHIN GROUP (ORDER BY monetary) OVER () AS m20,
        PERCENTILE_CONT(0.4) WITHIN GROUP (ORDER BY monetary) OVER () AS m40,
        PERCENTILE_CONT(0.6) WITHIN GROUP (ORDER BY monetary) OVER () AS m60,
        PERCENTILE_CONT(0.8) WITHIN GROUP (ORDER BY monetary) OVER () AS m80
    FROM #RfmBase
)
SELECT R.*, F.*, M.* INTO #Thresholds FROM R CROSS JOIN F CROSS JOIN M;

BEGIN TRY
    BEGIN TRANSACTION;
    DROP TABLE IF EXISTS retail.CustomerRfm;
    ;WITH Scored AS
    (
        SELECT base.*,
            CASE WHEN recency_days <= r20 THEN 5 WHEN recency_days <= r40 THEN 4
                 WHEN recency_days <= r60 THEN 3 WHEN recency_days <= r80 THEN 2 ELSE 1 END AS r_score,
            CASE WHEN frequency <= f20 THEN 1 WHEN frequency <= f40 THEN 2
                 WHEN frequency <= f60 THEN 3 WHEN frequency <= f80 THEN 4 ELSE 5 END AS f_score,
            CASE WHEN monetary <= m20 THEN 1 WHEN monetary <= m40 THEN 2
                 WHEN monetary <= m60 THEN 3 WHEN monetary <= m80 THEN 4 ELSE 5 END AS m_score
        FROM #RfmBase base CROSS JOIN #Thresholds
    )
    SELECT customer_id, country, first_purchase_date, last_purchase_date,
           recency_days, frequency, monetary, monetary_pence, tenure_days,
           r_score, f_score, m_score,
           CONCAT(r_score, f_score, m_score) AS rfm_score,
           CONVERT(nvarchar(40), CASE
               WHEN recency_days > 180 THEN N'Lost'
               WHEN recency_days > 90 THEN N'At Risk'
               WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN N'Champions'
               WHEN f_score >= 4 THEN N'Loyal'
               WHEN recency_days <= 30 AND frequency = 1 THEN N'New'
               ELSE N'Needs Attention'
           END) AS segment,
           CONVERT(int, CASE WHEN recency_days > 90 THEN 1 ELSE 0 END) AS is_churned,
           CONVERT(nvarchar(30), CASE WHEN recency_days > 90 THEN N'Churned'
               WHEN recency_days > 60 THEN N'At Risk' ELSE N'Active' END) AS lifecycle_status,
           @SnapshotDate AS snapshot_date
    INTO retail.CustomerRfm
    FROM Scored;

    CREATE UNIQUE CLUSTERED INDEX IX_CustomerRfm_Customer
        ON retail.CustomerRfm(customer_id);

    DROP TABLE IF EXISTS retail.RfmThresholds;
    SELECT * INTO retail.RfmThresholds FROM #Thresholds;
    COMMIT TRANSACTION;
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;

SELECT segment, COUNT_BIG(*) AS customers,
       SUM(monetary) AS gross_sales_gbp,
       SUM(is_churned) AS churned_customers,
       CONVERT(decimal(8,4), AVG(CONVERT(float, is_churned))) AS churn_rate
FROM retail.CustomerRfm
GROUP BY segment
ORDER BY gross_sales_gbp DESC;

