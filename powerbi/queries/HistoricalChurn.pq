let
    Source = Csv.Document(File.Contents(BaseFolder & "/data/processed/historical_churn.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Headers, {
        {"year_month", type text},
        {"as_of_date", type date},
        {"total_customers", Int64.Type},
        {"churned_customers", Int64.Type},
        {"churn_rate", type number},
        {"threshold_days", Int64.Type}
    }, "en-US")
in
    Typed
