/*
  Convert normalized staging values, remove exact duplicates, and retain identified
  positive purchases. Monetary value is gross positive sales, not net sales/profit:
  cancellations, returns, nonpositive prices and anonymous customers are excluded.
  Duplicates compare the eight business columns, never source_row_id.
*/
SET NOCOUNT ON;
SET XACT_ABORT ON;
IF OBJECT_ID(N'retail.RawTransactions', N'U') IS NULL
    THROW 50003, 'Run 01_import_staging.sql first.', 1;

BEGIN TRY
    BEGIN TRANSACTION;

    DROP TABLE IF EXISTS #Typed;
    SELECT source_row_id,
           NULLIF(LTRIM(RTRIM(invoice)), N'') AS invoice,
           NULLIF(LTRIM(RTRIM(stock_code)), N'') AS stock_code,
           NULLIF(LTRIM(RTRIM(description)), N'') AS description,
           TRY_CONVERT(float, NULLIF(quantity, N'')) AS quantity,
           TRY_CONVERT(datetime2(0), NULLIF(invoice_date, N''), 126) AS invoice_date,
           TRY_CONVERT(float, NULLIF(unit_price, N'')) AS unit_price,
           NULLIF(LTRIM(RTRIM(customer_id)), N'') AS customer_id,
           NULLIF(LTRIM(RTRIM(country)), N'') AS country
    INTO #Typed
    FROM retail.RawTransactions;

    DECLARE @SnapshotDate date =
        (SELECT DATEADD(day, 1, CONVERT(date, MAX(invoice_date))) FROM #Typed);
    IF @SnapshotDate IS NULL
        THROW 50004, 'No valid dates were imported.', 1;

    DROP TABLE IF EXISTS #Classified;
    ;WITH Ranked AS
    (
        SELECT *, ROW_NUMBER() OVER
        (
            PARTITION BY invoice, stock_code, description, quantity,
                         invoice_date, unit_price, customer_id, country
            ORDER BY source_row_id
        ) AS duplicate_rank
        FROM #Typed
    )
    SELECT *, CASE
        WHEN duplicate_rank > 1 THEN N'exact_duplicate'
        WHEN customer_id IS NULL THEN N'missing_customer_id'
        WHEN invoice_date IS NULL THEN N'invalid_or_missing_invoice_date'
        WHEN invoice IS NULL THEN N'missing_invoice'
        WHEN UPPER(LEFT(invoice, 1)) = N'C' THEN N'cancellation_invoice'
        WHEN quantity IS NULL OR quantity <= 0 THEN N'nonpositive_or_invalid_quantity'
        WHEN unit_price IS NULL OR unit_price <= 0 THEN N'nonpositive_or_invalid_unit_price'
        ELSE N'kept'
    END AS disposition
    INTO #Classified
    FROM Ranked;

    DROP TABLE IF EXISTS retail.CleanTransactions;
    SELECT source_row_id, invoice, stock_code, description, quantity,
           invoice_date, unit_price, customer_id, COALESCE(country, N'Unknown') AS country,
           -- NumPy rint uses nearest-even. SQL ROUND alone uses half-away-from-zero.
           -- Values here are positive. Work in float to match the Python calculation,
           -- then store integer pennies so aggregate monetary totals are exact.
           CONVERT(bigint,
               CASE WHEN amount.raw_pence - FLOOR(amount.raw_pence) < 0.5
                    THEN FLOOR(amount.raw_pence)
                    WHEN amount.raw_pence - FLOOR(amount.raw_pence) > 0.5
                    THEN CEILING(amount.raw_pence)
                    ELSE FLOOR(amount.raw_pence)
                         + CONVERT(bigint, FLOOR(amount.raw_pence)) % 2
               END
           ) AS revenue_pence
    INTO retail.CleanTransactions
    FROM #Classified
    CROSS APPLY (SELECT (quantity * unit_price) * CONVERT(float, 100) AS raw_pence) amount
    WHERE disposition = N'kept';

    CREATE UNIQUE CLUSTERED INDEX IX_CleanTransactions_Source
        ON retail.CleanTransactions(source_row_id);
    CREATE NONCLUSTERED INDEX IX_CleanTransactions_CustomerDate
        ON retail.CleanTransactions(customer_id, invoice_date)
        INCLUDE(invoice, revenue_pence, country);

    DROP TABLE IF EXISTS retail.CleaningAudit;
    SELECT disposition, COUNT_BIG(*) AS row_count
    INTO retail.CleaningAudit
    FROM #Classified
    GROUP BY disposition;

    DROP TABLE IF EXISTS retail.AnalysisConfig;
    SELECT @SnapshotDate AS snapshot_date, CONVERT(int, 90) AS churn_threshold_days,
           CONVERT(int, 60) AS at_risk_after_days,
           (SELECT COUNT_BIG(*) FROM retail.RawTransactions) AS raw_rows
    INTO retail.AnalysisConfig;

    IF NOT EXISTS (SELECT 1 FROM retail.CleanTransactions)
        THROW 50005, 'Cleaning produced no eligible purchases.', 1;
    COMMIT TRANSACTION;
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;

SELECT * FROM retail.CleaningAudit ORDER BY disposition;
SELECT * FROM retail.AnalysisConfig;
SELECT COUNT_BIG(*) AS cleaned_rows, COUNT(DISTINCT customer_id) AS customers,
       SUM(revenue_pence) AS gross_sales_pence,
       CONVERT(decimal(20,2), SUM(revenue_pence) / 100.0) AS gross_sales_gbp
FROM retail.CleanTransactions;

