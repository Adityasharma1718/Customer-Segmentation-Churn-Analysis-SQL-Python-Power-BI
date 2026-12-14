/*
  Customer Segmentation & Churn Analysis — SQL Server 2017+
  Run in a dedicated, user-created analytics database with compatibility >= 110.
  Generate retail_staging.csv with the Python export option described in README.md.
  The file path is interpreted on the SQL Server host, not necessarily this PC.
  This script replaces only retail.RawTransactions; it never creates/drops a database.
*/
SET NOCOUNT ON;
SET XACT_ABORT ON;

DECLARE @CsvPath nvarchar(4000) = N'<absolute server-side path to retail_staging.csv>';
IF @CsvPath LIKE N'<%'
    THROW 50001, 'Set @CsvPath to the exported UTF-8 CSV on the SQL Server host.', 1;

IF SCHEMA_ID(N'retail') IS NULL
    EXEC(N'CREATE SCHEMA retail AUTHORIZATION dbo;');

IF OBJECT_ID(N'retail.RawTransactions', N'U') IS NULL
BEGIN
    CREATE TABLE retail.RawTransactions
    (
        source_row_id bigint NOT NULL PRIMARY KEY,
        invoice nvarchar(50) COLLATE Latin1_General_100_BIN2 NULL,
        stock_code nvarchar(50) COLLATE Latin1_General_100_BIN2 NULL,
        description nvarchar(1000) COLLATE Latin1_General_100_BIN2 NULL,
        quantity nvarchar(80) NULL,
        invoice_date nvarchar(80) NULL,
        unit_price nvarchar(80) NULL,
        customer_id nvarchar(80) COLLATE Latin1_General_100_BIN2 NULL,
        country nvarchar(100) COLLATE Latin1_General_100_BIN2 NULL
    );
END;

BEGIN TRY
    BEGIN TRANSACTION;
    TRUNCATE TABLE retail.RawTransactions;
    -- Escaping apostrophes keeps the path a string literal in the dynamic SQL.
    DECLARE @ImportSql nvarchar(max) =
        N'BULK INSERT retail.RawTransactions FROM ''' + REPLACE(@CsvPath, N'''', N'''''') +
        N''' WITH (FORMAT = ''CSV'', FIRSTROW = 2, FIELDQUOTE = ''"'', '
        + N'FIELDTERMINATOR = '','', ROWTERMINATOR = ''0x0a'', '
        + N'CODEPAGE = ''65001'', KEEPNULLS, TABLOCK);';
    EXEC sys.sp_executesql @ImportSql;

    IF NOT EXISTS (SELECT 1 FROM retail.RawTransactions)
        THROW 50002, 'No rows loaded; check the CSV and path.', 1;
    COMMIT TRANSACTION;
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;

SELECT COUNT_BIG(*) AS imported_rows, MIN(source_row_id) AS first_source_row,
       MAX(source_row_id) AS last_source_row
FROM retail.RawTransactions;

