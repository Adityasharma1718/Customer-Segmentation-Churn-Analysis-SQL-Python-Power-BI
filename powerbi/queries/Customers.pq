let
    Source = Csv.Document(File.Contents(BaseFolder & "/data/processed/customer_rfm.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Headers, {
        {"customer_id", type text},
        {"country", type text},
        {"first_purchase_date", type date},
        {"last_purchase_date", type date},
        {"recency_days", Int64.Type},
        {"frequency", Int64.Type},
        {"monetary", Currency.Type},
        {"tenure_days", Int64.Type},
        {"r_score", Int64.Type},
        {"f_score", Int64.Type},
        {"m_score", Int64.Type},
        {"rfm_score", type text},
        {"segment", type text},
        {"is_churned", Int64.Type},
        {"lifecycle_status", type text},
        {"snapshot_date", type date}
    }, "en-US")
in
    Typed
